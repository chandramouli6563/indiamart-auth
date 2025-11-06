import { create } from 'zustand';
import axios from 'axios';
import Constants from 'expo-constants';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL || '';

interface CartItem {
  product_id: string;
  quantity: number;
  product?: any;
}

interface Cart {
  items: CartItem[];
  total: number;
}

interface CartState {
  cartCount: number;
  cart: Cart | null;
  isLoading: boolean;
  fetchCart: (token: string) => Promise<void>;
  addToCart: (token: string, productId: string, quantity: number) => Promise<void>;
  updateCartItem: (token: string, productId: string, quantity: number) => Promise<void>;
  refreshCartCount: (token: string) => Promise<void>;
}

export const useCartStore = create<CartState>((set, get) => ({
  cartCount: 0,
  cart: null,
  isLoading: false,

  fetchCart: async (token: string) => {
    if (!token) return;
    
    set({ isLoading: true });
    try {
      const response = await axios.get(`${API_URL}/api/cart`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      
      const cart = response.data;
      const count = cart.items?.reduce((sum: number, item: CartItem) => sum + item.quantity, 0) || 0;
      
      set({
        cart,
        cartCount: count,
        isLoading: false,
      });
    } catch (error) {
      console.error('Failed to fetch cart:', error);
      set({ isLoading: false });
    }
  },

  addToCart: async (token: string, productId: string, quantity: number = 1) => {
    if (!token) return;
    
    try {
      await axios.post(
        `${API_URL}/api/cart/add`,
        { product_id: productId, quantity },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      // Refresh cart count
      await get().fetchCart(token);
    } catch (error) {
      console.error('Failed to add to cart:', error);
      throw error;
    }
  },

  updateCartItem: async (token: string, productId: string, quantity: number) => {
    if (!token) return;
    
    try {
      await axios.post(
        `${API_URL}/api/cart/update?product_id=${productId}&quantity=${quantity}`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      // Refresh cart count
      await get().fetchCart(token);
    } catch (error) {
      console.error('Failed to update cart:', error);
      throw error;
    }
  },

  refreshCartCount: async (token: string) => {
    await get().fetchCart(token);
  },
}));
