#!/usr/bin/env python3
"""
Additional Backend Tests for Edge Cases
"""

import requests
import json

BACKEND_URL = "https://trade-stack-check.preview.emergentagent.com/api"

def test_duplicate_registration():
    """Test registering with same email twice"""
    print("🔍 Testing Duplicate Registration...")
    
    payload = {
        "email": "duplicate@test.com",
        "name": "Duplicate User",
        "password": "password123"
    }
    
    # First registration
    response1 = requests.post(f"{BACKEND_URL}/auth/register", json=payload, timeout=10)
    
    # Second registration with same email
    response2 = requests.post(f"{BACKEND_URL}/auth/register", json=payload, timeout=10)
    
    if response1.status_code == 200 and response2.status_code == 400:
        print("✅ Duplicate registration correctly handled")
        return True
    else:
        print(f"❌ Duplicate registration test failed")
        print(f"   First: {response1.status_code}, Second: {response2.status_code}")
        return False

def test_malformed_requests():
    """Test malformed request payloads"""
    print("\n🔍 Testing Malformed Requests...")
    
    # Missing required fields
    invalid_payloads = [
        {},  # Empty payload
        {"email": "test@test.com"},  # Missing name and password
        {"name": "Test", "password": "pass"},  # Missing email
        {"email": "invalid-email", "name": "Test", "password": "pass"},  # Invalid email
    ]
    
    all_passed = True
    for i, payload in enumerate(invalid_payloads):
        response = requests.post(f"{BACKEND_URL}/auth/register", json=payload, timeout=10)
        if response.status_code not in [400, 422]:  # Should be bad request or validation error
            print(f"❌ Malformed request {i+1} not properly rejected: {response.status_code}")
            all_passed = False
    
    if all_passed:
        print("✅ Malformed requests correctly rejected")
        return True
    else:
        return False

def test_token_validation():
    """Test JWT token validation"""
    print("\n🔍 Testing Token Validation...")
    
    # Test with invalid token
    headers = {"Authorization": "Bearer invalid_token_here"}
    response = requests.get(f"{BACKEND_URL}/auth/me", headers=headers, timeout=10)
    
    if response.status_code == 401:
        print("✅ Invalid token correctly rejected")
        return True
    else:
        print(f"❌ Invalid token test failed: {response.status_code}")
        return False

def run_additional_tests():
    """Run additional edge case tests"""
    print("🧪 Running Additional Backend Tests")
    print("=" * 50)
    
    tests = [
        test_duplicate_registration,
        test_malformed_requests,
        test_token_validation,
    ]
    
    passed = 0
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
    
    print(f"\nAdditional Tests: {passed}/{len(tests)} passed")
    return passed == len(tests)

if __name__ == "__main__":
    run_additional_tests()