import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
  Platform,
  Modal,
} from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';
import { api } from '../utils/api';
import { useAuthStore } from '../store/authStore';
import Toast from 'react-native-toast-message';

// Dynamic import for react-native-razorpay (only works in production/custom dev client)
let RazorpayCheckout: any = null;
try {
  RazorpayCheckout = require('react-native-razorpay');
} catch (e) {
  console.log('Razorpay SDK not available in Expo Go');
}

interface Address {
  id: string;
  name: string;
  phone: string;
  street: string;
  city: string;
  state: string;
  pincode: string;
  country: string;
  is_default: boolean;
}

interface CartItem {
  product_id: string;
  quantity: number;
  price_snapshot: number;
  product: any;
}

export default function CheckoutScreen() {
  const router = useRouter();
  const { user } = useAuthStore();
  const [cartItems, setCartItems] = useState<CartItem[]>([]);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [selectedAddress, setSelectedAddress] = useState<Address | null>(null);
  const [loading, setLoading] = useState(true);
  const [processingPayment, setProcessingPayment] = useState(false);
  const [total, setTotal] = useState(0);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [paymentDetails, setPaymentDetails] = useState<any>(null);

  useEffect(() => {
    fetchCheckoutData();
  }, []);

  const fetchCheckoutData = async () => {
    try {
      const [cartRes, addressRes] = await Promise.all([
        api.get('/cart'),
        api.get('/address'),
      ]);

      setCartItems(cartRes.data.items || []);
      setTotal(cartRes.data.total || 0);
      setAddresses(addressRes.data);

      // Select default address if available
      const defaultAddr = addressRes.data.find((addr: Address) => addr.is_default);
      if (defaultAddr) {
        setSelectedAddress(defaultAddr);
      } else if (addressRes.data.length > 0) {
        setSelectedAddress(addressRes.data[0]);
      }
    } catch (error) {
      console.error('Error fetching checkout data:', error);
      Alert.alert('Error', 'Failed to load checkout data');
    } finally {
      setLoading(false);
    }
  };

  const handlePayment = async () => {
    // Validation checks
    if (!selectedAddress) {
      Toast.show({
        type: 'error',
        text1: 'No Address',
        text2: 'Please select a delivery address',
      });
      return;
    }

    if (cartItems.length === 0) {
      Toast.show({
        type: 'error',
        text1: 'Empty Cart',
        text2: 'Your cart is empty',
      });
      return;
    }

    console.log('🚀 Starting payment flow...');
    setProcessingPayment(true);

    // Timeout protection - reset loading after 30 seconds
    const timeoutId = setTimeout(() => {
      console.warn('⚠️ Payment flow timeout - resetting loading state');
      setProcessingPayment(false);
      Toast.show({
        type: 'error',
        text1: 'Payment Timeout',
        text2: 'Payment is taking too long. Please try again.',
      });
    }, 30000);

    try {
      // Step 1: Create Razorpay order on backend
      console.log('📦 Creating order on backend...');
      const orderItems = cartItems.map(item => ({
        product_id: item.product_id,
        title: item.product.title,
        quantity: item.quantity,
        price: item.price_snapshot,
        image: item.product.images?.[0] || null,
      }));

      const orderData = {
        shipping_address: {
          street: selectedAddress.street,
          city: selectedAddress.city,
          state: selectedAddress.state,
          pincode: selectedAddress.pincode,
          country: selectedAddress.country,
          is_default: selectedAddress.is_default,
        },
        items: orderItems,
      };

      const orderResponse = await api.post('/orders/razorpay/create', orderData);
      const { order_id, amount, currency, key, db_order_id } = orderResponse.data;
      
      console.log('✅ Order created:', { order_id, amount, currency });

      // Clear timeout since we're proceeding
      clearTimeout(timeoutId);

      // Step 2: Detect environment and payment method
      const isExpoGo = !RazorpayCheckout || __DEV__;
      const isNativeBuild = RazorpayCheckout && Platform.OS !== 'web';

      console.log('🔍 Environment:', { 
        isExpoGo, 
        isNativeBuild, 
        platform: Platform.OS,
        hasSDK: !!RazorpayCheckout 
      });

      if (isNativeBuild && !isExpoGo) {
        // Native mobile Razorpay checkout (works in production builds)
        console.log('💳 Launching native Razorpay SDK...');
        
        const options = {
          description: 'Order Payment',
          image: 'https://i.imgur.com/3g7nmJC.png',
          currency: currency,
          key: key,
          amount: (amount * 100).toString(), // Convert to paise
          name: 'IndiaMART',
          order_id: order_id,
          prefill: {
            email: user?.email || '',
            contact: user?.phone || selectedAddress.phone || '',
            name: user?.name || selectedAddress.name || '',
          },
          theme: { color: '#FF6B35' },
        };

        console.log('🎨 Razorpay options:', options);

        try {
          const data = await RazorpayCheckout.open(options);
          console.log('✅ Payment successful:', data);
          
          // Payment successful - verify on backend
          await verifyPayment(
            data.razorpay_payment_id,
            data.razorpay_order_id,
            data.razorpay_signature,
            db_order_id
          );
        } catch (error: any) {
          // Payment failed or cancelled
          console.error('❌ Payment error:', error);
          
          setProcessingPayment(false);
          
          // Check if user cancelled
          if (error.code === 0 || error.description?.includes('cancelled')) {
            Toast.show({
              type: 'info',
              text1: 'Payment Cancelled',
              text2: 'You cancelled the payment',
            });
          } else {
            Toast.show({
              type: 'error',
              text1: 'Payment Failed',
              text2: error.description || 'Payment failed. Please try again.',
            });
          }
        }
      } else {
        // Expo Go / Development / Web Mode - Show modal
        console.log('🧪 Using test payment simulation');
        
        // Clear timeout as we're showing simulation
        clearTimeout(timeoutId);
        
        // Store payment details and show modal
        setPaymentDetails({ order_id, amount, db_order_id });
        setProcessingPayment(false);
        setShowPaymentModal(true);
        
        Toast.show({
          type: 'info',
          text1: 'Development Mode',
          text2: 'Using test payment simulation',
        });
      }
    } catch (error: any) {
      console.error('❌ Error in payment flow:', error);
      clearTimeout(timeoutId);
      
      setProcessingPayment(false);
      
      Toast.show({
        type: 'error',
        text1: 'Payment Error',
        text2: error.response?.data?.detail || error.message || 'Failed to initiate payment',
      });
    }
  };

  const verifyPayment = async (
    razorpay_payment_id: string,
    razorpay_order_id: string,
    razorpay_signature: string,
    db_order_id: string
  ) => {
    console.log('🔐 Verifying payment on backend...');
    
    try {
      // Step 3: Verify payment on backend
      const response = await api.post('/orders/razorpay/verify', {
        razorpay_payment_id,
        razorpay_order_id,
        razorpay_signature,
      });

      console.log('✅ Payment verified successfully:', response.data);

      // Payment verified successfully
      Toast.show({
        type: 'success',
        text1: 'Payment Successful! 🎉',
        text2: 'Your order has been placed',
        position: 'top',
        visibilityTime: 3000,
      });

      // Refresh cart to show empty state
      setCartItems([]);
      setTotal(0);

      // Redirect to orders page
      setTimeout(() => {
        setProcessingPayment(false);
        router.replace('/orders');
      }, 2000);
    } catch (error: any) {
      console.error('❌ Error verifying payment:', error);
      
      setProcessingPayment(false);
      
      Toast.show({
        type: 'error',
        text1: 'Verification Failed',
        text2: error.response?.data?.detail || 'Failed to verify payment. Contact support if payment was deducted.',
        position: 'top',
        visibilityTime: 5000,
      });
    }
  };

  const createOrder = async () => {
    try {
      const orderItems = cartItems.map(item => ({
        product_id: item.product_id,
        title: item.product.title,
        quantity: item.quantity,
        price: item.price_snapshot,
        image: item.product.images?.[0] || null,
      }));

      const orderData = {
        shipping_address: {
          street: selectedAddress!.street,
          city: selectedAddress!.city,
          state: selectedAddress!.state,
          pincode: selectedAddress!.pincode,
          country: selectedAddress!.country,
          is_default: selectedAddress!.is_default,
        },
        items: orderItems,
      };

      await api.post('/orders/create', orderData);

      Alert.alert(
        'Success!',
        'Your order has been placed successfully',
        [
          { text: 'View Orders', onPress: () => router.replace('/orders') },
          { text: 'Continue Shopping', onPress: () => router.replace('/(tabs)/home') },
        ]
      );
    } catch (error: any) {
      console.error('Error creating order:', error);
      Alert.alert('Error', error.response?.data?.detail || 'Failed to create order');
    } finally {
      setProcessingPayment(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#FF6B35" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#1A1A1A" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Checkout</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView style={styles.content} showsVerticalScrollIndicator={false}>
        {/* Delivery Address */}
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>Delivery Address</Text>
            <TouchableOpacity onPress={() => router.push('/address')}>
              <Text style={styles.changeButton}>
                {addresses.length === 0 ? 'Add Address' : 'Change'}
              </Text>
            </TouchableOpacity>
          </View>

          {selectedAddress ? (
            <View style={styles.addressCard}>
              <View style={styles.addressHeader}>
                <Ionicons name="location" size={20} color="#FF6B35" />
                <Text style={styles.addressName}>{selectedAddress.name}</Text>
              </View>
              <Text style={styles.addressText}>
                {selectedAddress.street}, {selectedAddress.city}
              </Text>
              <Text style={styles.addressText}>
                {selectedAddress.state}, {selectedAddress.pincode}
              </Text>
              <Text style={styles.addressPhone}>Phone: {selectedAddress.phone}</Text>
            </View>
          ) : (
            <TouchableOpacity
              style={styles.addAddressCard}
              onPress={() => router.push('/address')}
            >
              <Ionicons name="add-circle-outline" size={32} color="#FF6B35" />
              <Text style={styles.addAddressText}>Add Delivery Address</Text>
            </TouchableOpacity>
          )}
        </View>

        {/* Order Summary */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Order Summary</Text>
          {cartItems.map((item) => (
            <View key={item.product_id} style={styles.orderItem}>
              <Text style={styles.orderItemName} numberOfLines={1}>
                {item.product.title}
              </Text>
              <Text style={styles.orderItemQty}>x{item.quantity}</Text>
              <Text style={styles.orderItemPrice}>
                ₹{(item.price_snapshot * item.quantity).toFixed(2)}
              </Text>
            </View>
          ))}
        </View>

        {/* Price Details */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Price Details</Text>
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Subtotal</Text>
            <Text style={styles.priceValue}>₹{total.toFixed(2)}</Text>
          </View>
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Delivery Charges</Text>
            <Text style={styles.priceFree}>FREE</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.priceRow}>
            <Text style={styles.totalLabel}>Total Amount</Text>
            <Text style={styles.totalValue}>₹{total.toFixed(2)}</Text>
          </View>
        </View>

        <View style={{ height: 100 }} />
      </ScrollView>

      {/* Payment Button */}
      <View style={styles.footer}>
        <View style={styles.totalContainer}>
          <Text style={styles.footerLabel}>Total</Text>
          <Text style={styles.footerTotal}>₹{total.toFixed(2)}</Text>
        </View>
        <TouchableOpacity
          style={[
            styles.payButton,
            (processingPayment || !selectedAddress || cartItems.length === 0) && styles.payButtonDisabled,
          ]}
          onPress={handlePayment}
          disabled={processingPayment || !selectedAddress || cartItems.length === 0}
        >
          {processingPayment ? (
            <ActivityIndicator color="#FFF" />
          ) : (
            <Text style={styles.payButtonText}>Proceed to Payment</Text>
          )}
        </TouchableOpacity>
      </View>

      {/* Test Payment Modal */}
      <Modal
        visible={showPaymentModal}
        transparent
        animationType="fade"
        onRequestClose={() => {
          setShowPaymentModal(false);
          setPaymentDetails(null);
        }}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Ionicons name="card" size={48} color="#FF6B35" />
              <Text style={styles.modalTitle}>Test Payment</Text>
            </View>

            <View style={styles.modalBody}>
              <Text style={styles.modalText}>
                💳 Amount: <Text style={styles.modalBold}>₹{paymentDetails?.amount?.toFixed(2)}</Text>
              </Text>
              <Text style={styles.modalText}>
                🔖 Order ID: <Text style={styles.modalSmall}>{paymentDetails?.order_id}</Text>
              </Text>
              
              <View style={styles.modalInfoBox}>
                <Ionicons name="information-circle" size={20} color="#FF6B35" />
                <Text style={styles.modalInfo}>
                  You're in development mode. For real payments, build with EAS.
                </Text>
              </View>

              <Text style={styles.modalInstruction}>Test the payment flow:</Text>
            </View>

            <View style={styles.modalActions}>
              <TouchableOpacity
                style={styles.modalButtonSecondary}
                onPress={() => {
                  console.log('❌ User cancelled test payment');
                  setShowPaymentModal(false);
                  setPaymentDetails(null);
                  Toast.show({
                    type: 'error',
                    text1: 'Payment Cancelled',
                    text2: 'You cancelled the payment',
                  });
                }}
              >
                <Text style={styles.modalButtonSecondaryText}>Cancel Payment</Text>
              </TouchableOpacity>

              <TouchableOpacity
                style={styles.modalButtonPrimary}
                onPress={async () => {
                  if (!paymentDetails) return;
                  
                  console.log('✅ Simulating successful payment...');
                  setShowPaymentModal(false);
                  setProcessingPayment(true);
                  
                  // Simulate successful payment with fake credentials
                  await verifyPayment(
                    'pay_test_' + Date.now(),
                    paymentDetails.order_id,
                    'sig_test_' + Date.now(),
                    paymentDetails.db_order_id
                  );
                }}
              >
                <Ionicons name="checkmark-circle" size={20} color="#FFF" />
                <Text style={styles.modalButtonPrimaryText}>Test Success</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
  },
  backButton: {
    padding: 8,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1A1A1A',
  },
  content: {
    flex: 1,
  },
  section: {
    backgroundColor: '#FFFFFF',
    padding: 16,
    marginTop: 12,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1A1A1A',
  },
  changeButton: {
    fontSize: 14,
    color: '#FF6B35',
    fontWeight: '600',
  },
  addressCard: {
    padding: 16,
    backgroundColor: '#F9F9F9',
    borderRadius: 8,
    borderWidth: 2,
    borderColor: '#FF6B35',
  },
  addressHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 8,
  },
  addressName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1A1A1A',
  },
  addressText: {
    fontSize: 14,
    color: '#666',
    marginBottom: 4,
  },
  addressPhone: {
    fontSize: 14,
    color: '#666',
    marginTop: 4,
  },
  addAddressCard: {
    padding: 32,
    backgroundColor: '#F9F9F9',
    borderRadius: 8,
    borderWidth: 2,
    borderStyle: 'dashed',
    borderColor: '#E0E0E0',
    alignItems: 'center',
    gap: 12,
  },
  addAddressText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FF6B35',
  },
  orderItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
  },
  orderItemName: {
    flex: 1,
    fontSize: 14,
    color: '#1A1A1A',
  },
  orderItemQty: {
    fontSize: 14,
    color: '#666',
    marginHorizontal: 16,
  },
  orderItemPrice: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1A1A1A',
  },
  priceRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 8,
  },
  priceLabel: {
    fontSize: 14,
    color: '#666',
  },
  priceValue: {
    fontSize: 14,
    color: '#1A1A1A',
  },
  priceFree: {
    fontSize: 14,
    color: '#4CAF50',
    fontWeight: '600',
  },
  divider: {
    height: 1,
    backgroundColor: '#E0E0E0',
    marginVertical: 12,
  },
  totalLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1A1A1A',
  },
  totalValue: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  footer: {
    padding: 16,
    backgroundColor: '#FFFFFF',
    borderTopWidth: 1,
    borderTopColor: '#F0F0F0',
  },
  totalContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  footerLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: '#666',
  },
  footerTotal: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  payButton: {
    backgroundColor: '#FF6B35',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
  },
  payButtonDisabled: {
    opacity: 0.5,
  },
  payButtonText: {
    color: '#FFF',
    fontSize: 18,
    fontWeight: '600',
  },
  // Modal styles
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  modalContent: {
    backgroundColor: '#FFF',
    borderRadius: 16,
    width: '100%',
    maxWidth: 400,
    padding: 24,
  },
  modalHeader: {
    alignItems: 'center',
    marginBottom: 20,
  },
  modalTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1A1A1A',
    marginTop: 12,
  },
  modalBody: {
    marginBottom: 24,
  },
  modalText: {
    fontSize: 16,
    color: '#333',
    marginBottom: 12,
  },
  modalBold: {
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  modalSmall: {
    fontSize: 12,
    color: '#666',
  },
  modalInfoBox: {
    flexDirection: 'row',
    backgroundColor: '#FFF5F0',
    padding: 12,
    borderRadius: 8,
    marginVertical: 16,
    gap: 8,
  },
  modalInfo: {
    flex: 1,
    fontSize: 13,
    color: '#666',
    lineHeight: 18,
  },
  modalInstruction: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1A1A1A',
    marginTop: 8,
  },
  modalActions: {
    flexDirection: 'row',
    gap: 12,
  },
  modalButtonSecondary: {
    flex: 1,
    paddingVertical: 14,
    paddingHorizontal: 20,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#E0E0E0',
    alignItems: 'center',
  },
  modalButtonSecondaryText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#666',
  },
  modalButtonPrimary: {
    flex: 1,
    flexDirection: 'row',
    paddingVertical: 14,
    paddingHorizontal: 20,
    borderRadius: 12,
    backgroundColor: '#4CAF50',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  modalButtonPrimaryText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FFF',
  },
});