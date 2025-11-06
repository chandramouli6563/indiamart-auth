#!/usr/bin/env python3
"""
Simple Backend API Test for Authentication and Core APIs
"""

import requests
import json

BASE_URL = "http://localhost:8001/api"

def test_auth_signup():
    """Test signup functionality"""
    print("=== Testing Signup ===")
    
    # Test creating new buyer
    new_buyer = {
        "name": "Test Buyer New",
        "email": "newbuyer@test.com", 
        "password": "testpass123",
        "phone": "+91 9876543299",
        "role": "buyer"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/signup", json=new_buyer)
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data and "user" in data:
                print("✅ Signup - New Buyer: SUCCESS - JWT token received")
                user = data["user"]
                required_fields = ["id", "name", "email", "role"]
                if all(field in user for field in required_fields):
                    print("✅ Signup - User Object: SUCCESS - All required fields present")
                else:
                    print("❌ Signup - User Object: FAIL - Missing required fields")
            else:
                print("❌ Signup - New Buyer: FAIL - No token or user in response")
        else:
            print(f"❌ Signup - New Buyer: FAIL - Status {response.status_code}")
    except Exception as e:
        print(f"❌ Signup - New Buyer: FAIL - Exception: {e}")
    
    # Test creating new seller
    new_seller = {
        "name": "Test Seller New",
        "email": "newseller@test.com",
        "password": "testpass123", 
        "phone": "+91 9876543298",
        "role": "seller"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/signup", json=new_seller)
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data:
                print("✅ Signup - New Seller: SUCCESS - JWT token received")
            else:
                print("❌ Signup - New Seller: FAIL - No token in response")
        else:
            print(f"❌ Signup - New Seller: FAIL - Status {response.status_code}")
    except Exception as e:
        print(f"❌ Signup - New Seller: FAIL - Exception: {e}")

def test_auth_login():
    """Test login functionality"""
    print("\n=== Testing Login ===")
    
    buyer_creds = {"email": "buyer@test.com", "password": "password123"}
    seller_creds = {"email": "seller@test.com", "password": "password123"}
    invalid_creds = {"email": "invalid@test.com", "password": "wrongpass"}
    
    tokens = {}
    
    # Test buyer login
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=buyer_creds)
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data:
                tokens["buyer"] = data["access_token"]
                print("✅ Login - Buyer: SUCCESS - JWT token received")
            else:
                print("❌ Login - Buyer: FAIL - No token in response")
        else:
            print(f"❌ Login - Buyer: FAIL - Status {response.status_code}")
    except Exception as e:
        print(f"❌ Login - Buyer: FAIL - Exception: {e}")
    
    # Test seller login
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=seller_creds)
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data:
                tokens["seller"] = data["access_token"]
                print("✅ Login - Seller: SUCCESS - JWT token received")
            else:
                print("❌ Login - Seller: FAIL - No token in response")
        else:
            print(f"❌ Login - Seller: FAIL - Status {response.status_code}")
    except Exception as e:
        print(f"❌ Login - Seller: FAIL - Exception: {e}")
    
    # Test invalid credentials
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=invalid_creds)
        if response.status_code == 401:
            print("✅ Login - Invalid Credentials: SUCCESS - Correctly rejected with 401")
        else:
            print(f"❌ Login - Invalid Credentials: FAIL - Expected 401, got {response.status_code}")
    except Exception as e:
        print(f"❌ Login - Invalid Credentials: FAIL - Exception: {e}")
    
    return tokens

def test_auth_me(tokens):
    """Test get current user"""
    print("\n=== Testing Get Current User ===")
    
    # Test with valid token
    if "buyer" in tokens:
        try:
            headers = {"Authorization": f"Bearer {tokens['buyer']}"}
            response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
            if response.status_code == 200:
                data = response.json()
                if "id" in data and "email" in data:
                    print(f"✅ Get Current User - Valid Token: SUCCESS - Retrieved user {data.get('email')}")
                else:
                    print("❌ Get Current User - Valid Token: FAIL - Missing user fields")
            else:
                print(f"❌ Get Current User - Valid Token: FAIL - Status {response.status_code}")
        except Exception as e:
            print(f"❌ Get Current User - Valid Token: FAIL - Exception: {e}")
    else:
        print("❌ Get Current User - Valid Token: FAIL - No buyer token available")
    
    # Test with invalid token
    try:
        headers = {"Authorization": "Bearer invalid_token"}
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        if response.status_code in [401, 403]:
            print("✅ Get Current User - Invalid Token: SUCCESS - Correctly rejected")
        else:
            print(f"❌ Get Current User - Invalid Token: FAIL - Expected 401/403, got {response.status_code}")
    except Exception as e:
        print(f"❌ Get Current User - Invalid Token: FAIL - Exception: {e}")
    
    # Test with missing token
    try:
        response = requests.get(f"{BASE_URL}/auth/me")
        if response.status_code in [401, 403, 422]:
            print("✅ Get Current User - Missing Token: SUCCESS - Correctly rejected")
        else:
            print(f"❌ Get Current User - Missing Token: FAIL - Expected 401/403/422, got {response.status_code}")
    except Exception as e:
        print(f"❌ Get Current User - Missing Token: FAIL - Exception: {e}")

def test_categories_api():
    """Test categories API"""
    print("\n=== Testing Categories API ===")
    
    try:
        response = requests.get(f"{BASE_URL}/categories")
        if response.status_code == 200:
            categories = response.json()
            if isinstance(categories, list):
                count = len(categories)
                if count == 5:
                    print(f"✅ Categories API: SUCCESS - Retrieved {count} categories as expected")
                    
                    # Check structure
                    if categories and all(key in categories[0] for key in ["id", "name"]):
                        print("✅ Categories Structure: SUCCESS - Proper structure with id and name")
                    else:
                        print("❌ Categories Structure: FAIL - Missing required fields")
                else:
                    print(f"❌ Categories API: FAIL - Expected 5 categories, got {count}")
            else:
                print("❌ Categories API: FAIL - Response is not a list")
        else:
            print(f"❌ Categories API: FAIL - Status {response.status_code}")
    except Exception as e:
        print(f"❌ Categories API: FAIL - Exception: {e}")

def test_products_api():
    """Test products API"""
    print("\n=== Testing Products API ===")
    
    try:
        response = requests.get(f"{BASE_URL}/products")
        if response.status_code == 200:
            products = response.json()
            if isinstance(products, list):
                count = len(products)
                if count == 6:
                    print(f"✅ Products API: SUCCESS - Retrieved {count} products as expected")
                    
                    # Check seller details
                    if products:
                        first_product = products[0]
                        seller_fields = ["seller_name", "seller_phone", "seller_email"]
                        if all(field in first_product for field in seller_fields):
                            print("✅ Products Seller Details: SUCCESS - Products contain seller details")
                        else:
                            missing = [f for f in seller_fields if f not in first_product]
                            print(f"❌ Products Seller Details: FAIL - Missing fields: {missing}")
                else:
                    print(f"❌ Products API: FAIL - Expected 6 products, got {count}")
            else:
                print("❌ Products API: FAIL - Response is not a list")
        else:
            print(f"❌ Products API: FAIL - Status {response.status_code}")
    except Exception as e:
        print(f"❌ Products API: FAIL - Exception: {e}")

def test_banners_api():
    """Test banners API"""
    print("\n=== Testing Banners API ===")
    
    try:
        response = requests.get(f"{BASE_URL}/banners")
        if response.status_code == 200:
            banners = response.json()
            if isinstance(banners, list):
                count = len(banners)
                if count == 3:
                    print(f"✅ Banners API: SUCCESS - Retrieved {count} banners as expected")
                    
                    # Check structure
                    if banners:
                        first_banner = banners[0]
                        required_fields = ["id", "title", "subtitle", "image", "link_type", "is_active", "order"]
                        if all(field in first_banner for field in required_fields):
                            print("✅ Banners Structure: SUCCESS - All required fields present")
                        else:
                            missing = [f for f in required_fields if f not in first_banner]
                            print(f"❌ Banners Structure: FAIL - Missing fields: {missing}")
                else:
                    print(f"❌ Banners API: FAIL - Expected 3 banners, got {count}")
            else:
                print("❌ Banners API: FAIL - Response is not a list")
        else:
            print(f"❌ Banners API: FAIL - Status {response.status_code}")
    except Exception as e:
        print(f"❌ Banners API: FAIL - Exception: {e}")

def main():
    print("🚀 Starting Backend API Tests")
    print(f"Backend URL: {BASE_URL}")
    print("=" * 60)
    
    # Run all tests
    test_auth_signup()
    tokens = test_auth_login()
    test_auth_me(tokens)
    test_categories_api()
    test_products_api()
    test_banners_api()
    
    print("\n" + "=" * 60)
    print("🏁 Backend API Testing Complete")
    print("=" * 60)

if __name__ == "__main__":
    main()