import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  Image,
  ActivityIndicator,
  RefreshControl,
  Dimensions,
  FlatList,
} from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';
import { api } from '../../utils/api';
import { useAuthStore } from '../../store/authStore';
import { useCartStore } from '../../store/cartStore';

const { width } = Dimensions.get('window');

interface Product {
  id: string;
  title: string;
  price: number;
  images: string[];
  rating: number;
  moq: number;
  unit: string;
}

interface Category {
  id: string;
  name: string;
  slug: string;
}

interface Banner {
  id: string;
  title: string;
  subtitle: string;
  image: string;
  link_type: string;
  link_id?: string;
}

export default function HomeScreen() {
  const router = useRouter();
  const { user, token } = useAuthStore();
  const { cartCount, fetchCart } = useCartStore();
  const [searchQuery, setSearchQuery] = useState('');
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [banners, setBanners] = useState<Banner[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [activeBannerIndex, setActiveBannerIndex] = useState(0);
  const bannerScrollRef = useRef<FlatList>(null);

  const fetchData = async () => {
    try {
      const [bannersRes, categoriesRes, productsRes] = await Promise.all([
        api.get('/banners'),
        api.get('/categories'),
        api.get('/products', { params: { limit: 20, sort: 'created_at' } }),
      ]);
      setBanners(bannersRes.data);
      setCategories(categoriesRes.data);
      setProducts(productsRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Fetch cart count if user is logged in
    if (token) {
      fetchCart(token);
    }
  }, [token]);

  // Auto-scroll banners
  useEffect(() => {
    if (banners.length > 1) {
      const interval = setInterval(() => {
        setActiveBannerIndex((prevIndex) => {
          const nextIndex = (prevIndex + 1) % banners.length;
          bannerScrollRef.current?.scrollToIndex({
            index: nextIndex,
            animated: true,
          });
          return nextIndex;
        });
      }, 4000);
      return () => clearInterval(interval);
    }
  }, [banners.length]);

  const onRefresh = () => {
    setRefreshing(true);
    fetchData();
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    try {
      setLoading(true);
      const response = await api.get('/products', {
        params: { search: searchQuery, limit: 20 },
      });
      setProducts(response.data);
    } catch (error) {
      console.error('Error searching products:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleBannerPress = (banner: Banner) => {
    if (banner.link_type === 'category' && banner.link_id) {
      const category = categories.find(c => c.id === banner.link_id);
      if (category) {
        router.push(`/category/${banner.link_id}?name=${encodeURIComponent(category.name)}`);
      }
    } else if (banner.link_type === 'product' && banner.link_id) {
      router.push(`/product/${banner.link_id}`);
    }
  };

  const renderBanner = ({ item }: { item: Banner }) => (
    <TouchableOpacity
      style={styles.bannerItem}
      onPress={() => handleBannerPress(item)}
      activeOpacity={0.9}
    >
      <Image
        source={{ uri: item.image }}
        style={styles.bannerImage}
        resizeMode="cover"
      />
      <View style={styles.bannerOverlay}>
        <Text style={styles.bannerTitle}>{item.title}</Text>
        {item.subtitle && (
          <Text style={styles.bannerSubtitle}>{item.subtitle}</Text>
        )}
      </View>
    </TouchableOpacity>
  );

  const renderCategory = (category: Category, index: number) => {
    const colors = ['#4A90E2', '#E94B3C', '#50C878', '#FF6B35', '#9B59B6'];
    const icons = ['laptop-outline', 'shirt-outline', 'home-outline', 'car-outline', 'construct-outline'];
    
    return (
      <TouchableOpacity
        key={category.id}
        style={styles.categoryItem}
        onPress={() => router.push(`/category/${category.id}?name=${encodeURIComponent(category.name)}`)}
      >
        <View style={[styles.categoryIcon, { backgroundColor: `${colors[index % colors.length]}15` }]}>
          <Ionicons name={icons[index % icons.length] as any} size={28} color={colors[index % colors.length]} />
        </View>
        <Text style={styles.categoryName} numberOfLines={2}>{category.name}</Text>
      </TouchableOpacity>
    );
  };

  const renderProductCard = (product: Product) => (
    <TouchableOpacity
      key={product.id}
      style={styles.productCard}
      onPress={() => router.push(`/product/${product.id}`)}
    >
      <View style={styles.productImage}>
        {product.images && product.images.length > 0 ? (
          <Image
            source={{ uri: product.images[0] }}
            style={styles.productImage}
            resizeMode="cover"
          />
        ) : (
          <View style={[styles.productImage, styles.placeholderImage]}>
            <Ionicons name="image-outline" size={40} color="#CCC" />
          </View>
        )}
      </View>
      <View style={styles.productInfo}>
        <Text style={styles.productTitle} numberOfLines={2}>
          {product.title}
        </Text>
        <View style={styles.productFooter}>
          <Text style={styles.productPrice}>₹{product.price}</Text>
          {product.rating > 0 && (
            <View style={styles.ratingContainer}>
              <Ionicons name="star" size={14} color="#FFA500" />
              <Text style={styles.ratingText}>{product.rating.toFixed(1)}</Text>
            </View>
          )}
        </View>
        <Text style={styles.moqText}>
          MOQ: {product.moq} {product.unit}
        </Text>
      </View>
    </TouchableOpacity>
  );

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <View style={styles.headerTop}>
          <Text style={styles.headerTitle}>IndiaMART</Text>
          <View style={styles.headerIcons}>
            <TouchableOpacity
              onPress={() => router.push('/wishlist')}
              style={styles.iconButton}
            >
              <Ionicons name="heart-outline" size={24} color="#1A1A1A" />
            </TouchableOpacity>
            <TouchableOpacity
              onPress={() => router.push('/(tabs)/cart')}
              style={styles.iconButton}
            >
              <Ionicons name="cart-outline" size={24} color="#1A1A1A" />
              {cartCount > 0 && (
                <View style={styles.badge}>
                  <Text style={styles.badgeText}>{cartCount}</Text>
                </View>
              )}
            </TouchableOpacity>
          </View>
        </View>
        <Text style={styles.welcomeText}>Welcome, {user?.name || 'Guest'}!</Text>
        
        <View style={styles.searchContainer}>
          <Ionicons name="search" size={20} color="#666" style={styles.searchIcon} />
          <TextInput
            style={styles.searchInput}
            placeholder="Search products..."
            value={searchQuery}
            onChangeText={setSearchQuery}
            onSubmitEditing={handleSearch}
            placeholderTextColor="#999"
          />
          {searchQuery.length > 0 && (
            <TouchableOpacity
              onPress={() => {
                setSearchQuery('');
                fetchData();
              }}
            >
              <Ionicons name="close-circle" size={20} color="#999" />
            </TouchableOpacity>
          )}
        </View>
      </View>

      <ScrollView
        style={styles.content}
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
      >
        {/* Banner Carousel */}
        {banners.length > 0 && (
          <View style={styles.bannerContainer}>
            <FlatList
              ref={bannerScrollRef}
              data={banners}
              renderItem={renderBanner}
              keyExtractor={(item) => item.id}
              horizontal
              pagingEnabled
              showsHorizontalScrollIndicator={false}
              onMomentumScrollEnd={(event) => {
                const index = Math.round(event.nativeEvent.contentOffset.x / width);
                setActiveBannerIndex(index);
              }}
            />
            <View style={styles.bannerDots}>
              {banners.map((_, index) => (
                <View
                  key={index}
                  style={[
                    styles.dot,
                    index === activeBannerIndex && styles.activeDot,
                  ]}
                />
              ))}
            </View>
          </View>
        )}

        {/* Categories Section */}
        {categories.length > 0 && (
          <>
            <View style={styles.sectionHeader}>
              <Text style={styles.sectionTitle}>Shop by Category</Text>
              <TouchableOpacity onPress={() => router.push('/(tabs)/categories')}>
                <Text style={styles.seeAll}>See All</Text>
              </TouchableOpacity>
            </View>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              style={styles.categoriesScroll}
              contentContainerStyle={styles.categoriesContainer}
            >
              {categories.slice(0, 8).map((category, index) => renderCategory(category, index))}
            </ScrollView>
          </>
        )}

        {/* Deals of the Day Section */}
        {products.length > 0 && (
          <>
            <View style={styles.dealsHeader}>
              <View style={styles.dealsHeaderContent}>
                <Ionicons name="flash" size={24} color="#FF6B35" />
                <Text style={styles.dealsTitle}>Deals of the Day</Text>
              </View>
              <Text style={styles.dealsSubtitle}>Limited time offers</Text>
            </View>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              style={styles.dealsScroll}
              contentContainerStyle={styles.dealsContainer}
            >
              {products.slice(0, 5).map((product) => (
                <TouchableOpacity
                  key={`deal-${product.id}`}
                  style={styles.dealCard}
                  onPress={() => router.push(`/product/${product.id}`)}
                >
                  {product.images && product.images.length > 0 ? (
                    <Image
                      source={{ uri: product.images[0] }}
                      style={styles.dealImage}
                      resizeMode="cover"
                    />
                  ) : (
                    <View style={[styles.dealImage, styles.placeholderImage]}>
                      <Ionicons name="image-outline" size={40} color="#CCC" />
                    </View>
                  )}
                  <View style={styles.dealBadge}>
                    <Text style={styles.dealBadgeText}>HOT</Text>
                  </View>
                  <View style={styles.dealInfo}>
                    <Text style={styles.dealProductTitle} numberOfLines={2}>
                      {product.title}
                    </Text>
                    <Text style={styles.dealPrice}>₹{product.price}</Text>
                    {product.rating > 0 && (
                      <View style={styles.ratingContainer}>
                        <Ionicons name="star" size={14} color="#FFA500" />
                        <Text style={styles.ratingText}>{product.rating.toFixed(1)}</Text>
                      </View>
                    )}
                  </View>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </>
        )}

        {/* New Arrivals Section */}
        {products.length > 0 && (
          <>
            <View style={styles.sectionHeader}>
              <View style={styles.sectionHeaderWithIcon}>
                <Ionicons name="sparkles" size={20} color="#9B59B6" />
                <Text style={styles.sectionTitle}>New Arrivals</Text>
              </View>
              <TouchableOpacity>
                <Text style={styles.seeAll}>View All</Text>
              </TouchableOpacity>
            </View>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.horizontalProductContainer}
            >
              {products.slice(0, 4).map((product) => (
                <TouchableOpacity
                  key={`new-${product.id}`}
                  style={styles.horizontalProductCard}
                  onPress={() => router.push(`/product/${product.id}`)}
                >
                  {product.images && product.images.length > 0 ? (
                    <Image
                      source={{ uri: product.images[0] }}
                      style={styles.horizontalProductImage}
                      resizeMode="cover"
                    />
                  ) : (
                    <View style={[styles.horizontalProductImage, styles.placeholderImage]}>
                      <Ionicons name="image-outline" size={30} color="#CCC" />
                    </View>
                  )}
                  <View style={styles.newBadge}>
                    <Text style={styles.newBadgeText}>NEW</Text>
                  </View>
                  <View style={styles.horizontalProductInfo}>
                    <Text style={styles.horizontalProductTitle} numberOfLines={2}>
                      {product.title}
                    </Text>
                    <Text style={styles.horizontalProductPrice}>₹{product.price}</Text>
                  </View>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </>
        )}

        {/* Top Selling Items Section */}
        {products.length > 0 && (
          <>
            <View style={styles.sectionHeader}>
              <View style={styles.sectionHeaderWithIcon}>
                <Ionicons name="trophy" size={20} color="#FFD700" />
                <Text style={styles.sectionTitle}>Top Selling Items</Text>
              </View>
              <TouchableOpacity>
                <Text style={styles.seeAll}>View All</Text>
              </TouchableOpacity>
            </View>
            <View style={styles.topSellingContainer}>
              {products.slice(0, 3).map((product, index) => (
                <TouchableOpacity
                  key={`top-${product.id}`}
                  style={styles.topSellingCard}
                  onPress={() => router.push(`/product/${product.id}`)}
                >
                  <View style={styles.rankBadge}>
                    <Text style={styles.rankText}>{index + 1}</Text>
                  </View>
                  {product.images && product.images.length > 0 ? (
                    <Image
                      source={{ uri: product.images[0] }}
                      style={styles.topSellingImage}
                      resizeMode="cover"
                    />
                  ) : (
                    <View style={[styles.topSellingImage, styles.placeholderImage]}>
                      <Ionicons name="image-outline" size={24} color="#CCC" />
                    </View>
                  )}
                  <View style={styles.topSellingInfo}>
                    <Text style={styles.topSellingTitle} numberOfLines={2}>
                      {product.title}
                    </Text>
                    <Text style={styles.topSellingPrice}>₹{product.price}</Text>
                    {product.rating > 0 && (
                      <View style={styles.ratingContainer}>
                        <Ionicons name="star" size={12} color="#FFA500" />
                        <Text style={styles.ratingSmallText}>{product.rating.toFixed(1)}</Text>
                      </View>
                    )}
                  </View>
                </TouchableOpacity>
              ))}
            </View>
          </>
        )}

        {/* Recommended For You Section */}
        {products.length > 0 && (
          <>
            <View style={styles.sectionHeader}>
              <View style={styles.sectionHeaderWithIcon}>
                <Ionicons name="heart" size={20} color="#E74C3C" />
                <Text style={styles.sectionTitle}>Recommended For You</Text>
              </View>
            </View>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.horizontalProductContainer}
            >
              {products.slice(0, 5).map((product) => (
                <TouchableOpacity
                  key={`rec-${product.id}`}
                  style={styles.horizontalProductCard}
                  onPress={() => router.push(`/product/${product.id}`)}
                >
                  {product.images && product.images.length > 0 ? (
                    <Image
                      source={{ uri: product.images[0] }}
                      style={styles.horizontalProductImage}
                      resizeMode="cover"
                    />
                  ) : (
                    <View style={[styles.horizontalProductImage, styles.placeholderImage]}>
                      <Ionicons name="image-outline" size={30} color="#CCC" />
                    </View>
                  )}
                  <View style={styles.horizontalProductInfo}>
                    <Text style={styles.horizontalProductTitle} numberOfLines={2}>
                      {product.title}
                    </Text>
                    <Text style={styles.horizontalProductPrice}>₹{product.price}</Text>
                  </View>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </>
        )}

        {/* Recently Viewed Section */}
        {products.length > 0 && (
          <>
            <View style={styles.sectionHeader}>
              <View style={styles.sectionHeaderWithIcon}>
                <Ionicons name="time" size={20} color="#3498DB" />
                <Text style={styles.sectionTitle}>Recently Viewed</Text>
              </View>
            </View>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.horizontalProductContainer}
            >
              {products.slice(0, 4).map((product) => (
                <TouchableOpacity
                  key={`recent-${product.id}`}
                  style={styles.horizontalProductCard}
                  onPress={() => router.push(`/product/${product.id}`)}
                >
                  {product.images && product.images.length > 0 ? (
                    <Image
                      source={{ uri: product.images[0] }}
                      style={styles.horizontalProductImage}
                      resizeMode="cover"
                    />
                  ) : (
                    <View style={[styles.horizontalProductImage, styles.placeholderImage]}>
                      <Ionicons name="image-outline" size={30} color="#CCC" />
                    </View>
                  )}
                  <View style={styles.horizontalProductInfo}>
                    <Text style={styles.horizontalProductTitle} numberOfLines={2}>
                      {product.title}
                    </Text>
                    <Text style={styles.horizontalProductPrice}>₹{product.price}</Text>
                  </View>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </>
        )}

        {/* Exclusive Offers Section */}
        {products.length > 0 && (
          <>
            <View style={styles.exclusiveHeader}>
              <View style={styles.exclusiveHeaderContent}>
                <Ionicons name="gift" size={24} color="#E74C3C" />
                <Text style={styles.exclusiveTitle}>Exclusive Offers for You</Text>
              </View>
              <Text style={styles.exclusiveSubtitle}>Special deals just for you!</Text>
            </View>
            <View style={styles.exclusiveContainer}>
              {products.slice(0, 2).map((product) => (
                <TouchableOpacity
                  key={`exclusive-${product.id}`}
                  style={styles.exclusiveCard}
                  onPress={() => router.push(`/product/${product.id}`)}
                >
                  {product.images && product.images.length > 0 ? (
                    <Image
                      source={{ uri: product.images[0] }}
                      style={styles.exclusiveImage}
                      resizeMode="cover"
                    />
                  ) : (
                    <View style={[styles.exclusiveImage, styles.placeholderImage]}>
                      <Ionicons name="image-outline" size={40} color="#CCC" />
                    </View>
                  )}
                  <View style={styles.exclusiveBadge}>
                    <Ionicons name="star" size={12} color="#FFF" />
                    <Text style={styles.exclusiveBadgeText}>EXCLUSIVE</Text>
                  </View>
                  <View style={styles.exclusiveInfo}>
                    <Text style={styles.exclusiveProductTitle} numberOfLines={2}>
                      {product.title}
                    </Text>
                    <View style={styles.exclusivePriceRow}>
                      <Text style={styles.exclusivePrice}>₹{product.price}</Text>
                      <Text style={styles.exclusiveDiscount}>30% OFF</Text>
                    </View>
                  </View>
                </TouchableOpacity>
              ))}
            </View>
          </>
        )}

        {user?.role === 'seller' && (
          <TouchableOpacity
            style={styles.addProductBanner}
            onPress={() => router.push('/product/add')}
          >
            <Ionicons name="add-circle" size={32} color="#FF6B35" />
            <Text style={styles.addProductText}>Add New Product</Text>
          </TouchableOpacity>
        )}

        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Featured Products</Text>
          <TouchableOpacity>
            <Text style={styles.seeAll}>See All</Text>
          </TouchableOpacity>
        </View>

        {loading ? (
          <View style={styles.loadingContainer}>
            <ActivityIndicator size="large" color="#FF6B35" />
          </View>
        ) : products.length === 0 ? (
          <View style={styles.emptyContainer}>
            <Ionicons name="cube-outline" size={64} color="#CCC" />
            <Text style={styles.emptyText}>No products found</Text>
            <Text style={styles.emptySubtext}>Check back later for new listings</Text>
          </View>
        ) : (
          <View style={styles.productsGrid}>
            {products.map((product) => renderProductCard(product))}
          </View>
        )}

        {/* Premium Sections - More coming below */}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#FFFFFF',
  },
  header: {
    paddingHorizontal: 16,
    paddingBottom: 16,
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
  },
  headerTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  headerIcons: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  iconButton: {
    padding: 8,
    position: 'relative',
  },
  badge: {
    position: 'absolute',
    top: 4,
    right: 4,
    backgroundColor: '#FF6B35',
    borderRadius: 10,
    minWidth: 18,
    height: 18,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 4,
  },
  badgeText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: 'bold',
  },
  welcomeText: {
    fontSize: 16,
    color: '#666',
    marginBottom: 16,
  },
  searchContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#F5F5F5',
    borderRadius: 12,
    paddingHorizontal: 16,
    height: 48,
  },
  searchIcon: {
    marginRight: 8,
  },
  searchInput: {
    flex: 1,
    fontSize: 16,
    color: '#1A1A1A',
  },
  content: {
    flex: 1,
  },
  bannerContainer: {
    height: 200,
    marginBottom: 16,
  },
  bannerItem: {
    width: width,
    height: 200,
  },
  bannerImage: {
    width: '100%',
    height: '100%',
  },
  bannerOverlay: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: 'rgba(0,0,0,0.5)',
    padding: 16,
  },
  bannerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 4,
  },
  bannerSubtitle: {
    fontSize: 14,
    color: '#FFFFFF',
  },
  bannerDots: {
    flexDirection: 'row',
    justifyContent: 'center',
    position: 'absolute',
    bottom: 8,
    left: 0,
    right: 0,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: 'rgba(255,255,255,0.5)',
    marginHorizontal: 4,
  },
  activeDot: {
    backgroundColor: '#FFFFFF',
    width: 24,
  },
  categoriesScroll: {
    marginBottom: 16,
  },
  categoriesContainer: {
    paddingHorizontal: 12,
  },
  categoryItem: {
    width: 100,
    marginHorizontal: 4,
    alignItems: 'center',
  },
  categoryIcon: {
    width: 64,
    height: 64,
    borderRadius: 32,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 8,
  },
  categoryName: {
    fontSize: 12,
    fontWeight: '600',
    color: '#1A1A1A',
    textAlign: 'center',
  },
  addProductBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#FFF5F0',
    padding: 16,
    margin: 16,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#FF6B35',
    borderStyle: 'dashed',
    gap: 12,
  },
  addProductText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FF6B35',
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    marginTop: 8,
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#1A1A1A',
  },
  seeAll: {
    fontSize: 14,
    color: '#FF6B35',
    fontWeight: '600',
  },
  productsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 8,
  },
  productCard: {
    width: '48%',
    margin: '1%',
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  productImage: {
    width: '100%',
    height: 150,
    backgroundColor: '#F5F5F5',
  },
  placeholderImage: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  productInfo: {
    padding: 12,
  },
  productTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1A1A1A',
    marginBottom: 8,
  },
  productFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
  },
  productPrice: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  ratingContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  ratingText: {
    fontSize: 12,
    color: '#666',
  },
  moqText: {
    fontSize: 12,
    color: '#999',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 40,
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 60,
  },
  emptyText: {
    fontSize: 18,
    fontWeight: '600',
    color: '#666',
    marginTop: 16,
  },
  emptySubtext: {
    fontSize: 14,
    color: '#999',
    marginTop: 8,
  },
  dealsHeader: {
    paddingHorizontal: 16,
    paddingVertical: 16,
    backgroundColor: '#FFF5F0',
    marginTop: 8,
  },
  dealsHeaderContent: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 4,
  },
  dealsTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#1A1A1A',
  },
  dealsSubtitle: {
    fontSize: 14,
    color: '#666',
  },
  dealsScroll: {
    marginBottom: 16,
  },
  dealsContainer: {
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  dealCard: {
    width: 160,
    marginHorizontal: 4,
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  dealImage: {
    width: '100%',
    height: 140,
    backgroundColor: '#F5F5F5',
  },
  dealBadge: {
    position: 'absolute',
    top: 8,
    right: 8,
    backgroundColor: '#FF6B35',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 4,
  },
  dealBadgeText: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: 'bold',
  },
  dealInfo: {
    padding: 12,
  },
  dealProductTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1A1A1A',
    marginBottom: 8,
  },
  dealPrice: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FF6B35',
    marginBottom: 4,
  },
  sectionHeaderWithIcon: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  horizontalProductContainer: {
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  horizontalProductCard: {
    width: 140,
    marginHorizontal: 4,
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  horizontalProductImage: {
    width: '100%',
    height: 120,
    backgroundColor: '#F5F5F5',
  },
  horizontalProductInfo: {
    padding: 10,
  },
  horizontalProductTitle: {
    fontSize: 13,
    fontWeight: '600',
    color: '#1A1A1A',
    marginBottom: 6,
  },
  horizontalProductPrice: {
    fontSize: 15,
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  newBadge: {
    position: 'absolute',
    top: 8,
    left: 8,
    backgroundColor: '#9B59B6',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 4,
  },
  newBadgeText: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: 'bold',
  },
  topSellingContainer: {
    paddingHorizontal: 16,
    marginBottom: 16,
  },
  topSellingCard: {
    flexDirection: 'row',
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    padding: 12,
    marginBottom: 12,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  rankBadge: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#FFD700',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  rankText: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  topSellingImage: {
    width: 80,
    height: 80,
    borderRadius: 8,
    backgroundColor: '#F5F5F5',
    marginRight: 12,
  },
  topSellingInfo: {
    flex: 1,
    justifyContent: 'center',
  },
  topSellingTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1A1A1A',
    marginBottom: 6,
  },
  topSellingPrice: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FF6B35',
    marginBottom: 4,
  },
  ratingSmallText: {
    fontSize: 11,
    color: '#666',
  },
  exclusiveHeader: {
    paddingHorizontal: 16,
    paddingVertical: 16,
    backgroundColor: '#FFF0F0',
    marginTop: 8,
  },
  exclusiveHeaderContent: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 4,
  },
  exclusiveTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#1A1A1A',
  },
  exclusiveSubtitle: {
    fontSize: 14,
    color: '#666',
  },
  exclusiveContainer: {
    paddingHorizontal: 16,
    paddingVertical: 16,
    marginBottom: 24,
  },
  exclusiveCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    overflow: 'hidden',
    marginBottom: 12,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  exclusiveImage: {
    width: '100%',
    height: 180,
    backgroundColor: '#F5F5F5',
  },
  exclusiveBadge: {
    position: 'absolute',
    top: 12,
    right: 12,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#E74C3C',
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 20,
    gap: 4,
  },
  exclusiveBadgeText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: 'bold',
  },
  exclusiveInfo: {
    padding: 16,
  },
  exclusiveProductTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1A1A1A',
    marginBottom: 8,
  },
  exclusivePriceRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  exclusivePrice: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FF6B35',
  },
  exclusiveDiscount: {
    fontSize: 14,
    fontWeight: '600',
    color: '#27AE60',
    backgroundColor: '#E8F8F5',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 4,
  },
});
