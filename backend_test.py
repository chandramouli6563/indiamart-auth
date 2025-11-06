#!/usr/bin/env python3
"""
Backend API Testing Script for IndiaMART-style Marketplace
Tests authentication flow and data fetching APIs critical for frontend
"""

import requests
import json
import sys
from typing import Dict, Any, Optional

# Backend URL from frontend configuration
BACKEND_URL = "http://localhost:8001/api"

# Test credentials from review request
BUYER_CREDENTIALS = {"email": "buyer@test.com", "password": "password123"}
SELLER_CREDENTIALS = {"email": "seller@test.com", "password": "password123"}

class BackendTester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.buyer_token = None
        self.seller_token = None
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        self.test_results.append({
            'test': test_name,
            'success': success,
            'details': details
        })
        print(f"{status}: {test_name}")
        if details:
            print(f"   Details: {details}")
        print()
    
    def make_request(self, method: str, endpoint: str, data: Dict = None, 
                    token: str = None, params: Dict = None) -> tuple[bool, Any]:
        """Make HTTP request and return (success, response_data)"""
        url = f"{self.base_url}{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if token:
            headers['Authorization'] = f'Bearer {token}'
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=headers, json=data, timeout=10)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=headers, json=data, timeout=10)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return False, f"Unsupported method: {method}"
            
            if response.status_code in [200, 201]:
                return True, response.json()
            else:
                return False, f"HTTP {response.status_code}: {response.text}"
                
        except requests.exceptions.ConnectionError:
            return False, "Connection refused - backend server not running"
        except requests.exceptions.Timeout:
            return False, "Request timeout"
        except Exception as e:
            return False, f"Request error: {str(e)}"
    
    def test_signup(self):
        """Test POST /api/auth/signup - Create new buyer account"""
        test_data = {
            "name": "Test Buyer User",
            "email": "testbuyer@example.com",
            "password": "testpassword123",
            "phone": "+91 9876543210",
            "role": "buyer"
        }
        
        success, response = self.make_request('POST', '/auth/signup', test_data)
        
        if success:
            # Verify response structure
            if 'access_token' in response and 'user' in response:
                user = response['user']
                required_fields = ['id', 'name', 'email', 'role']
                missing_fields = [field for field in required_fields if field not in user]
                
                if not missing_fields:
                    self.log_test("Authentication - Signup", True, 
                                f"Created buyer account with token and user object containing: {', '.join(required_fields)}")
                else:
                    self.log_test("Authentication - Signup", False, 
                                f"Missing user fields: {missing_fields}")
            else:
                self.log_test("Authentication - Signup", False, 
                            "Response missing access_token or user object")
        else:
            self.log_test("Authentication - Signup", False, response)
    
    def test_login(self):
        """Test POST /api/auth/login with seeded credentials"""
        # Test buyer login
        buyer_credentials = {
            "email": "buyer@test.com",
            "password": "password123"
        }
        
        success, response = self.make_request('POST', '/auth/login', buyer_credentials)
        
        if success:
            if 'access_token' in response and 'user' in response:
                self.buyer_token = response['access_token']
                user = response['user']
                if user.get('role') == 'buyer':
                    self.log_test("Authentication - Login (Buyer)", True, 
                                f"Authenticated buyer@test.com with role: {user['role']}")
                else:
                    self.log_test("Authentication - Login (Buyer)", False, 
                                f"Expected role 'buyer', got: {user.get('role')}")
            else:
                self.log_test("Authentication - Login (Buyer)", False, 
                            "Response missing access_token or user object")
        else:
            self.log_test("Authentication - Login (Buyer)", False, response)
        
        # Test seller login
        seller_credentials = {
            "email": "seller@test.com", 
            "password": "password123"
        }
        
        success, response = self.make_request('POST', '/auth/login', seller_credentials)
        
        if success:
            if 'access_token' in response and 'user' in response:
                self.seller_token = response['access_token']
                user = response['user']
                if user.get('role') == 'seller':
                    self.log_test("Authentication - Login (Seller)", True, 
                                f"Authenticated seller@test.com with role: {user['role']}")
                else:
                    self.log_test("Authentication - Login (Seller)", False, 
                                f"Expected role 'seller', got: {user.get('role')}")
            else:
                self.log_test("Authentication - Login (Seller)", False, 
                            "Response missing access_token or user object")
        else:
            self.log_test("Authentication - Login (Seller)", False, response)
    
    def test_categories(self):
        """Test GET /api/categories - Verify returns seeded categories"""
        success, response = self.make_request('GET', '/categories')
        
        if success:
            if isinstance(response, list):
                if len(response) == 5:
                    # Check if categories have proper structure
                    sample_category = response[0] if response else {}
                    required_fields = ['id', 'name']
                    has_required_fields = all(field in sample_category for field in required_fields)
                    
                    if has_required_fields:
                        self.log_test("Data Fetching - Categories", True, 
                                    f"Returns {len(response)} categories with proper structure (id, name)")
                    else:
                        self.log_test("Data Fetching - Categories", False, 
                                    f"Categories missing required fields: {required_fields}")
                else:
                    self.log_test("Data Fetching - Categories", False, 
                                f"Expected 5 categories from seed data, got: {len(response)}")
            else:
                self.log_test("Data Fetching - Categories", False, 
                            f"Expected list response, got: {type(response)}")
        else:
            self.log_test("Data Fetching - Categories", False, response)
    
    def test_products(self):
        """Test GET /api/products - Verify returns seeded products with seller details"""
        success, response = self.make_request('GET', '/products')
        
        if success:
            if isinstance(response, list):
                if len(response) == 6:
                    # Check if products have seller details
                    sample_product = response[0] if response else {}
                    seller_fields = ['seller_name', 'seller_phone', 'seller_email']
                    has_seller_fields = all(field in sample_product for field in seller_fields)
                    
                    if has_seller_fields:
                        self.log_test("Data Fetching - Products", True, 
                                    f"Returns {len(response)} products with complete seller details: {', '.join(seller_fields)}")
                    else:
                        missing_fields = [field for field in seller_fields if field not in sample_product]
                        self.log_test("Data Fetching - Products", False, 
                                    f"Products missing seller fields: {missing_fields}")
                else:
                    self.log_test("Data Fetching - Products", False, 
                                f"Expected 6 products from seed data, got: {len(response)}")
            else:
                self.log_test("Data Fetching - Products", False, 
                            f"Expected list response, got: {type(response)}")
        else:
            self.log_test("Data Fetching - Products", False, response)
    
    def test_banners(self):
        """Test GET /api/banners - Verify returns seeded banners"""
        success, response = self.make_request('GET', '/banners')
        
        if success:
            if isinstance(response, list):
                if len(response) == 3:
                    # Check banner structure
                    sample_banner = response[0] if response else {}
                    required_fields = ['id', 'title', 'subtitle', 'image', 'link_type', 'is_active', 'order']
                    has_required_fields = all(field in sample_banner for field in required_fields)
                    
                    if has_required_fields:
                        self.log_test("Data Fetching - Banners", True, 
                                    f"Returns {len(response)} banners with all required fields: {', '.join(required_fields)}")
                    else:
                        missing_fields = [field for field in required_fields if field not in sample_banner]
                        self.log_test("Data Fetching - Banners", False, 
                                    f"Banners missing required fields: {missing_fields}")
                else:
                    self.log_test("Data Fetching - Banners", False, 
                                f"Expected 3 banners from seed data, got: {len(response)}")
            else:
                self.log_test("Data Fetching - Banners", False, 
                            f"Expected list response, got: {type(response)}")
        else:
            self.log_test("Data Fetching - Banners", False, response)
    
    def test_cart_get(self):
        """Test GET /api/cart with buyer token"""
        if not self.buyer_token:
            self.log_test("Cart - Get Cart", False, "No buyer token available")
            return
        
        success, response = self.make_request('GET', '/cart', token=self.buyer_token)
        
        if success:
            # Check cart structure
            if 'items' in response and 'total' in response:
                self.log_test("Cart - Get Cart", True, 
                            f"Returns cart structure with items ({len(response['items'])}) and total ({response['total']})")
            else:
                self.log_test("Cart - Get Cart", False, 
                            "Cart response missing 'items' or 'total' fields")
        else:
            self.log_test("Cart - Get Cart", False, response)
    
    def test_cart_add(self):
        """Test POST /api/cart/add with buyer token"""
        if not self.buyer_token:
            self.log_test("Cart - Add to Cart", False, "No buyer token available")
            return
        
        # First get products to find a product ID
        success, products = self.make_request('GET', '/products')
        if not success or not products:
            self.log_test("Cart - Add to Cart", False, "Could not fetch products for testing")
            return
        
        first_product_id = products[0]['id']
        cart_item = {
            "product_id": first_product_id,
            "quantity": 2
        }
        
        success, response = self.make_request('POST', '/cart/add', cart_item, token=self.buyer_token)
        
        if success:
            if 'message' in response:
                self.log_test("Cart - Add to Cart", True, 
                            f"Successfully added product to cart: {response['message']}")
            else:
                self.log_test("Cart - Add to Cart", True, 
                            "Product added to cart (response structure varies)")
        else:
            self.log_test("Cart - Add to Cart", False, response)
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("=" * 60)
        print("BACKEND API TESTING - IndiaMART Marketplace")
        print("=" * 60)
        print(f"Testing backend at: {self.base_url}")
        print()
        
        # Test authentication APIs
        print("🔐 AUTHENTICATION TESTS")
        print("-" * 30)
        self.test_signup()
        self.test_login()
        
        # Test data fetching APIs
        print("📊 DATA FETCHING TESTS")
        print("-" * 30)
        self.test_categories()
        self.test_products()
        self.test_banners()
        
        # Test cart APIs (requires authentication)
        print("🛒 CART TESTS")
        print("-" * 30)
        self.test_cart_get()
        self.test_cart_add()
        
        # Summary
        print("=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if result['success'])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        print()
        
        # Show failed tests
        failed_tests = [result for result in self.test_results if not result['success']]
        if failed_tests:
            print("❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"   • {test['test']}: {test['details']}")
        else:
            print("🎉 ALL TESTS PASSED!")
        
        return passed == total

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)