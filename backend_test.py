import requests
import json
import sys
from datetime import datetime

class EasyMoneyAPITester:
    def __init__(self, base_url="https://repo-launch-preview.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.headers = {'Content-Type': 'application/json'}

    def run_test(self, name, method, endpoint, expected_status, data=None, check_response=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = self.headers.copy()
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        if data:
            print(f"   Data: {json.dumps(data, indent=2)}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)

            print(f"   Status: {response.status_code}")
            
            # Try to parse JSON response
            try:
                response_data = response.json()
                print(f"   Response: {json.dumps(response_data, indent=2)[:500]}")
            except:
                print(f"   Response (text): {response.text[:200]}")
                response_data = {}

            success = response.status_code == expected_status
            
            # Additional response checks
            if success and check_response:
                success = check_response(response_data)
            
            if success:
                self.tests_passed += 1
                print(f"✅ PASSED")
                return True, response_data
            else:
                print(f"❌ FAILED - Expected {expected_status}, got {response.status_code}")
                return False, response_data

        except Exception as e:
            print(f"❌ FAILED - Error: {str(e)}")
            return False, {}

    def test_demo_auth(self):
        """Test demo authentication"""
        username = f"test_player_{datetime.now().strftime('%H%M%S')}"
        success, response = self.run_test(
            "Demo Authentication", 
            "POST", 
            "auth/demo", 
            200, 
            {"username": username},
            lambda r: r.get('success') and r.get('token') and r.get('user', {}).get('balance') == 1000.0
        )
        
        if success and response.get('token'):
            self.token = response['token']
            self.user_id = response.get('user', {}).get('id')
            print(f"   ✅ Demo user created with 1000₽ balance")
            return True
        return False

    def test_payment_providers(self):
        """Test payment providers endpoint"""
        success, response = self.run_test(
            "Payment Providers",
            "GET",
            "payment/providers",
            200,
            check_response=lambda r: (
                r.get('success') and
                isinstance(r.get('providers'), list) and
                len(r.get('providers', [])) >= 4
            )
        )
        
        if success:
            providers = response.get('providers', [])
            provider_names = [p.get('name', p.get('id', '')) for p in providers]
            print(f"   Found providers: {provider_names}")
            
            # Check for required providers
            required_providers = ['1plat', 'cryptocloud', 'cryptobot', 'nicepay']
            found_providers = [p.get('id', '').lower() for p in providers]
            
            missing = [req for req in required_providers if not any(req in found.lower() for found in found_providers)]
            if missing:
                print(f"   ⚠️ Missing providers: {missing}")
                return False
            
            print(f"   ✅ All 4 required payment systems found")
        
        return success

    def test_admin_auth(self):
        """Test admin authentication with correct password"""
        admin_password = "ADMIn1@tim"
        success, response = self.run_test(
            "Admin Authentication",
            "POST",
            "admin/auth",
            200,
            {"password": admin_password},
            lambda r: r.get('success') and r.get('token')
        )
        return success

    def test_mines_game_flow(self):
        """Test Mines game complete flow"""
        if not self.token:
            print("❌ No auth token for game test")
            return False
        
        # Start mines game
        success, response = self.run_test(
            "Mines - Start Game",
            "POST",
            "games/mines/play",
            200,
            {"bet": 10, "bombs": 5},
            lambda r: r.get('success') and 'game_id' in r
        )
        
        if not success:
            return False
            
        # Check current game
        success, response = self.run_test(
            "Mines - Check Current Game",
            "GET",
            "games/mines/current",
            200,
            check_response=lambda r: r.get('success') and r.get('active')
        )
        
        return success

    def test_dice_game(self):
        """Test Dice game"""
        if not self.token:
            print("❌ No auth token for game test")
            return False
            
        success, response = self.run_test(
            "Dice - Play Game",
            "POST",
            "games/dice/play",
            200,
            {"bet": 10, "chance": 50, "type": "under"},
            lambda r: r.get('success') and 'roll' in r
        )
        
        return success

    def test_tower_game_flow(self):
        """Test Tower game flow"""
        if not self.token:
            print("❌ No auth token for game test")
            return False
            
        # Get tower config first
        success, config_response = self.run_test(
            "Tower - Get Config",
            "GET",
            "games/tower/config",
            200,
            check_response=lambda r: r.get('success') and 'multipliers' in r
        )
        
        if not success:
            return False
            
        # Start tower game
        success, response = self.run_test(
            "Tower - Start Game",
            "POST",
            "games/tower/start",
            200,
            {"bet": 10, "difficulty": "medium"},
            lambda r: r.get('success') and 'game_id' in r
        )
        
        return success

    def test_user_profile(self):
        """Test user profile endpoint"""
        if not self.token:
            print("❌ No auth token for profile test")
            return False
            
        success, response = self.run_test(
            "User Profile",
            "GET",
            "auth/me",
            200,
            check_response=lambda r: r.get('success') and r.get('user')
        )
        
        if success:
            user = response.get('user', {})
            balance = user.get('balance', 0)
            print(f"   User balance: {balance}₽")
            
        return success

    def test_chat_endpoints(self):
        """Test chat functionality"""
        if not self.token:
            print("❌ No auth token for chat test")
            return False
            
        # Get chat messages
        success, response = self.run_test(
            "Chat - Get Messages",
            "GET",
            "chat/messages",
            200,
            check_response=lambda r: r.get('success') and 'messages' in r
        )
        
        return success

    def test_history_endpoints(self):
        """Test history endpoints"""
        if not self.token:
            print("❌ No auth token for history test")  
            return False
            
        # Recent game history
        success, response = self.run_test(
            "Game History",
            "GET",
            "history/recent?limit=10",
            200,
            check_response=lambda r: r.get('success') and 'history' in r
        )
        
        return success

    def test_online_count(self):
        """Test online count endpoint"""
        success, response = self.run_test(
            "Online Count",
            "GET", 
            "online",
            200,
            check_response=lambda r: r.get('success') and 'online' in r
        )
        
        return success

def main():
    print("🎮 EASY MONEY Gaming Platform API Test")
    print("=" * 50)
    
    tester = EasyMoneyAPITester()
    
    # Core functionality tests
    tests = [
        ("Demo Authentication", tester.test_demo_auth),
        ("Payment Providers (4 systems)", tester.test_payment_providers),
        ("User Profile", tester.test_user_profile), 
        ("Online Count", tester.test_online_count),
        ("Mines Game Flow", tester.test_mines_game_flow),
        ("Dice Game", tester.test_dice_game),
        ("Tower Game Flow", tester.test_tower_game_flow),
        ("Chat System", tester.test_chat_endpoints),
        ("Game History", tester.test_history_endpoints),
        ("Admin Authentication", tester.test_admin_auth),
    ]
    
    print(f"\n🚀 Running {len(tests)} test suites...\n")
    
    failed_tests = []
    
    for test_name, test_func in tests:
        try:
            print(f"\n📋 {test_name}")
            print("-" * 40)
            result = test_func()
            if not result:
                failed_tests.append(test_name)
        except Exception as e:
            print(f"❌ {test_name} - Exception: {str(e)}")
            failed_tests.append(test_name)
    
    # Final results
    print(f"\n" + "="*60)
    print(f"📊 TEST RESULTS")
    print(f"="*60)
    print(f"Total Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Tests Failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "0%")
    
    if failed_tests:
        print(f"\n❌ Failed Test Suites:")
        for failed in failed_tests:
            print(f"   - {failed}")
    else:
        print(f"\n✅ All test suites completed successfully!")
    
    # Critical issues check
    critical_issues = []
    if "Demo Authentication" in failed_tests:
        critical_issues.append("Demo login not working - blocks all user flows")
    if "Payment Providers (4 systems)" in failed_tests:
        critical_issues.append("Payment providers missing - wallet functionality broken")
    if all(game in failed_tests for game in ["Mines Game Flow", "Dice Game", "Tower Game Flow"]):
        critical_issues.append("All games broken - core functionality unavailable")
    
    if critical_issues:
        print(f"\n🚨 CRITICAL ISSUES:")
        for issue in critical_issues:
            print(f"   - {issue}")
        return 1
        
    return 0 if not failed_tests else 1

if __name__ == "__main__":
    sys.exit(main())