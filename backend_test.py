#!/usr/bin/env python3
"""
XAU Trading Bot Backend API Test Suite
Tests core authentication and subscription endpoints
"""

import requests
import json
import sys
import os
from datetime import datetime

# Get backend URL from frontend .env
BACKEND_URL = "https://ai-trade-bot-21.preview.emergentagent.com/api"

class BackendTester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.session = requests.Session()
        self.auth_token = None
        self.admin_token = None
        self.test_user_email = f"testuser_{datetime.now().strftime('%Y%m%d_%H%M%S')}@xaubot.com"
        self.test_user_name = "Test User"
        self.test_user_password = "testpass123"
        self.admin_email = "admin@xaubot.com"
        self.admin_password = "admin123"
        self.terminal_id = None
        self.bridge_token = None
        
        # MT5 test credentials
        self.mt5_account_id = "261865470"
        self.mt5_server = "Exness-MT5Trial16"
        self.mt5_password = "test123"
        
        print(f"Testing backend at: {self.base_url}")
        print("=" * 60)

    def test_health_check(self):
        """Test GET /api/health endpoint"""
        print("🔍 Testing Health Check...")
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "healthy":
                    print("✅ Health check passed")
                    print(f"   Service: {data.get('service')}")
                    print(f"   Version: {data.get('version')}")
                    return True
                else:
                    print(f"❌ Health check failed - unexpected response: {data}")
                    return False
            else:
                print(f"❌ Health check failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Health check failed - Error: {str(e)}")
            return False

    def test_user_registration(self):
        """Test POST /api/auth/register endpoint"""
        print("\n🔍 Testing User Registration...")
        try:
            # First, try to clean up any existing test user
            self._cleanup_test_user()
            
            payload = {
                "email": self.test_user_email,
                "name": self.test_user_name,
                "password": self.test_user_password
            }
            
            response = self.session.post(
                f"{self.base_url}/auth/register",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.auth_token = data["access_token"]
                    print("✅ User registration successful")
                    print(f"   Message: {data.get('message')}")
                    print(f"   User ID: {data['user'].get('id')}")
                    print(f"   Trial ends: {data['user'].get('trial_ends_at')}")
                    return True
                else:
                    print(f"❌ Registration failed - missing required fields: {data}")
                    return False
            else:
                print(f"❌ Registration failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Registration failed - Error: {str(e)}")
            return False

    def test_user_login(self):
        """Test POST /api/auth/login endpoint"""
        print("\n🔍 Testing User Login...")
        try:
            payload = {
                "email": self.test_user_email,
                "password": self.test_user_password
            }
            
            response = self.session.post(
                f"{self.base_url}/auth/login",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.auth_token = data["access_token"]
                    print("✅ User login successful")
                    print(f"   Token type: {data.get('token_type')}")
                    print(f"   Subscription active: {data.get('subscription_active')}")
                    if data.get('subscription_message'):
                        print(f"   Message: {data.get('subscription_message')}")
                    return True
                else:
                    print(f"❌ Login failed - missing required fields: {data}")
                    return False
            else:
                print(f"❌ Login failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Login failed - Error: {str(e)}")
            return False

    def test_admin_login(self):
        """Test admin login"""
        print("\n🔍 Testing Admin Login...")
        try:
            payload = {
                "email": self.admin_email,
                "password": self.admin_password
            }
            
            response = self.session.post(
                f"{self.base_url}/auth/login",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.admin_token = data["access_token"]
                    user_role = data["user"].get("role")
                    print("✅ Admin login successful")
                    print(f"   Role: {user_role}")
                    print(f"   Subscription tier: {data['user'].get('subscription_tier')}")
                    return user_role == "admin"
                else:
                    print(f"❌ Admin login failed - missing required fields: {data}")
                    return False
            else:
                print(f"❌ Admin login failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Admin login failed - Error: {str(e)}")
            return False

    def test_get_current_user(self):
        """Test GET /api/auth/me endpoint"""
        print("\n🔍 Testing Get Current User...")
        try:
            if not self.auth_token:
                print("❌ No auth token available - skipping test")
                return False
                
            headers = {"Authorization": f"Bearer {self.auth_token}"}
            response = self.session.get(
                f"{self.base_url}/auth/me",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if "id" in data and "email" in data:
                    print("✅ Get current user successful")
                    print(f"   Email: {data.get('email')}")
                    print(f"   Name: {data.get('name')}")
                    print(f"   Role: {data.get('role')}")
                    print(f"   Subscription: {data.get('subscription_tier')}")
                    return True
                else:
                    print(f"❌ Get current user failed - missing required fields: {data}")
                    return False
            else:
                print(f"❌ Get current user failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Get current user failed - Error: {str(e)}")
            return False

    def test_subscription_tiers(self):
        """Test GET /api/subscriptions/tiers endpoint"""
        print("\n🔍 Testing Subscription Tiers...")
        try:
            response = self.session.get(f"{self.base_url}/subscriptions/tiers", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    print("✅ Subscription tiers retrieved successfully")
                    print(f"   Available tiers: {len(data)}")
                    for tier in data:
                        print(f"   - {tier.get('name', 'Unknown')}: ${tier.get('price', 0)} ({tier.get('tier', 'unknown')})")
                    return True
                else:
                    print(f"❌ Subscription tiers failed - unexpected response: {data}")
                    return False
            else:
                print(f"❌ Subscription tiers failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Subscription tiers failed - Error: {str(e)}")
            return False

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        print("\n🔍 Testing Invalid Login...")
        try:
            payload = {
                "email": "invalid@example.com",
                "password": "wrongpassword"
            }
            
            response = self.session.post(
                f"{self.base_url}/auth/login",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 401:
                print("✅ Invalid login correctly rejected")
                return True
            else:
                print(f"❌ Invalid login test failed - Expected 401, got {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Invalid login test failed - Error: {str(e)}")
            return False

    def test_unauthorized_access(self):
        """Test accessing protected endpoint without token"""
        print("\n🔍 Testing Unauthorized Access...")
        try:
            response = self.session.get(f"{self.base_url}/auth/me", timeout=10)
            
            if response.status_code == 401 or response.status_code == 403:
                print("✅ Unauthorized access correctly rejected")
                return True
            else:
                print(f"❌ Unauthorized access test failed - Expected 401/403, got {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Unauthorized access test failed - Error: {str(e)}")
            return False

    def _cleanup_test_user(self):
        """Helper to clean up test user if exists"""
        try:
            # Try to login as admin first
            if not self.admin_token:
                admin_payload = {
                    "email": self.admin_email,
                    "password": self.admin_password
                }
                admin_response = self.session.post(
                    f"{self.base_url}/auth/login",
                    json=admin_payload,
                    timeout=5
                )
                if admin_response.status_code == 200:
                    self.admin_token = admin_response.json().get("access_token")
            
            # Note: We don't have a delete user endpoint, so we'll just proceed
            # The registration will fail if user exists, which is expected behavior
        except:
            pass  # Ignore cleanup errors

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting XAU Trading Bot Backend Tests")
        print(f"Backend URL: {self.base_url}")
        print("=" * 60)
        
        tests = [
            ("Health Check", self.test_health_check),
            ("User Registration", self.test_user_registration),
            ("User Login", self.test_user_login),
            ("Get Current User", self.test_get_current_user),
            ("Admin Login", self.test_admin_login),
            ("Subscription Tiers", self.test_subscription_tiers),
            ("Invalid Login", self.test_invalid_login),
            ("Unauthorized Access", self.test_unauthorized_access),
        ]
        
        results = {}
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            try:
                result = test_func()
                results[test_name] = result
                if result:
                    passed += 1
            except Exception as e:
                print(f"❌ {test_name} failed with exception: {str(e)}")
                results[test_name] = False
        
        # Print summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status} {test_name}")
        
        print(f"\nOverall: {passed}/{total} tests passed ({(passed/total)*100:.1f}%)")
        
        if passed == total:
            print("🎉 All tests passed!")
            return True
        else:
            print(f"⚠️  {total - passed} test(s) failed")
            return False

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)