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

    def test_mt5_bridge_download(self):
        """Test GET /api/download/mt5-bridge endpoint"""
        print("\n🔍 Testing MT5 Bridge Download...")
        try:
            response = self.session.get(f"{self.base_url}/download/mt5-bridge", timeout=30)
            
            if response.status_code == 200:
                # Check if it's a ZIP file
                content_type = response.headers.get('content-type', '')
                content_disposition = response.headers.get('content-disposition', '')
                
                if 'application/zip' in content_type and 'XAUBot_MT5_Bridge.zip' in content_disposition:
                    # Check ZIP content
                    import zipfile
                    import io
                    
                    zip_buffer = io.BytesIO(response.content)
                    with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
                        file_list = zip_file.namelist()
                        required_files = [
                            "mt5_bridge_app.py",
                            "requirements.txt", 
                            "config.json",
                            "build_exe.bat",
                            "README.md"
                        ]
                        
                        missing_files = [f for f in required_files if f not in file_list]
                        
                        if not missing_files:
                            print("✅ MT5 Bridge download successful")
                            print(f"   ZIP contains all required files: {len(file_list)} files")
                            print(f"   File size: {len(response.content)} bytes")
                            return True
                        else:
                            print(f"❌ MT5 Bridge download failed - missing files: {missing_files}")
                            print(f"   Found files: {file_list}")
                            return False
                else:
                    print(f"❌ MT5 Bridge download failed - wrong content type or filename")
                    print(f"   Content-Type: {content_type}")
                    print(f"   Content-Disposition: {content_disposition}")
                    return False
            else:
                print(f"❌ MT5 Bridge download failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ MT5 Bridge download failed - Error: {str(e)}")
            return False

    def test_terminal_connect(self):
        """Test POST /api/terminals/connect endpoint"""
        print("\n🔍 Testing Terminal Connection...")
        try:
            if not self.auth_token:
                print("❌ No auth token available - skipping test")
                return False
                
            payload = {
                "account_id": self.mt5_account_id,
                "server": self.mt5_server,
                "password": self.mt5_password
            }
            
            headers = {"Authorization": f"Bearer {self.auth_token}"}
            response = self.session.post(
                f"{self.base_url}/terminals/connect",
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if "terminal_id" in data and "bridge_token" in data:
                    self.terminal_id = data["terminal_id"]
                    self.bridge_token = data["bridge_token"]
                    print("✅ Terminal connection successful")
                    print(f"   Terminal ID: {self.terminal_id}")
                    print(f"   Message: {data.get('message')}")
                    print(f"   Bridge URL: {data.get('bridge_url')}")
                    return True
                else:
                    print(f"❌ Terminal connection failed - missing required fields: {data}")
                    return False
            else:
                print(f"❌ Terminal connection failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Terminal connection failed - Error: {str(e)}")
            return False

    def test_get_terminals(self):
        """Test GET /api/terminals endpoint"""
        print("\n🔍 Testing Get Terminals...")
        try:
            if not self.auth_token:
                print("❌ No auth token available - skipping test")
                return False
                
            headers = {"Authorization": f"Bearer {self.auth_token}"}
            response = self.session.get(
                f"{self.base_url}/terminals/",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    print("✅ Get terminals successful")
                    print(f"   Found {len(data)} terminal(s)")
                    for terminal in data:
                        print(f"   - Account: {terminal.get('account_id')} | Status: {terminal.get('connection_status')}")
                    return True
                else:
                    print(f"❌ Get terminals failed - expected list, got: {type(data)}")
                    return False
            else:
                print(f"❌ Get terminals failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Get terminals failed - Error: {str(e)}")
            return False

    def test_get_bridge_token(self):
        """Test GET /api/terminals/{id}/bridge-token endpoint"""
        print("\n🔍 Testing Get Bridge Token...")
        try:
            if not self.auth_token or not self.terminal_id:
                print("❌ No auth token or terminal ID available - skipping test")
                return False
                
            headers = {"Authorization": f"Bearer {self.auth_token}"}
            response = self.session.get(
                f"{self.base_url}/terminals/{self.terminal_id}/bridge-token",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if "terminal_id" in data and "bridge_token" in data:
                    print("✅ Get bridge token successful")
                    print(f"   Terminal ID: {data.get('terminal_id')}")
                    print(f"   Account ID: {data.get('account_id')}")
                    print(f"   Server: {data.get('server')}")
                    return True
                else:
                    print(f"❌ Get bridge token failed - missing required fields: {data}")
                    return False
            else:
                print(f"❌ Get bridge token failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Get bridge token failed - Error: {str(e)}")
            return False

    def test_bot_control_start(self):
        """Test POST /api/trading/bot/control with start action (should fail - bridge not connected)"""
        print("\n🔍 Testing Bot Control Start (Expected to fail)...")
        try:
            if not self.auth_token or not self.terminal_id:
                print("❌ No auth token or terminal ID available - skipping test")
                return False
                
            payload = {
                "terminal_id": self.terminal_id,
                "action": "start"
            }
            
            headers = {"Authorization": f"Bearer {self.auth_token}"}
            response = self.session.post(
                f"{self.base_url}/trading/bot/control",
                json=payload,
                headers=headers,
                timeout=10
            )
            
            # This should fail with 400 because bridge is not connected
            if response.status_code == 400:
                data = response.json()
                if "bridge" in data.get("detail", "").lower():
                    print("✅ Bot control correctly failed - bridge not connected")
                    print(f"   Error message: {data.get('detail')}")
                    return True
                else:
                    print(f"❌ Bot control failed with wrong error: {data.get('detail')}")
                    return False
            else:
                print(f"❌ Bot control test failed - Expected 400, got {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Bot control test failed - Error: {str(e)}")
            return False

    def test_disconnect_terminal(self):
        """Test DELETE /api/terminals/{id} endpoint"""
        print("\n🔍 Testing Terminal Disconnect...")
        try:
            if not self.auth_token or not self.terminal_id:
                print("❌ No auth token or terminal ID available - skipping test")
                return False
                
            headers = {"Authorization": f"Bearer {self.auth_token}"}
            response = self.session.delete(
                f"{self.base_url}/terminals/{self.terminal_id}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Terminal disconnect successful")
                print(f"   Message: {data.get('message')}")
                return True
            else:
                print(f"❌ Terminal disconnect failed - Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Terminal disconnect failed - Error: {str(e)}")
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
            ("MT5 Bridge Download", self.test_mt5_bridge_download),
            ("Terminal Connection", self.test_terminal_connect),
            ("Get Terminals", self.test_get_terminals),
            ("Get Bridge Token", self.test_get_bridge_token),
            ("Bot Control Start (Expected Fail)", self.test_bot_control_start),
            ("Terminal Disconnect", self.test_disconnect_terminal),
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