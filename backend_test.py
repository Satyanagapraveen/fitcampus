import requests
import sys
import json
from datetime import datetime, timedelta
import uuid

class FitCampusAPITester:
    def __init__(self, base_url="https://student-fitness-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.trainer_token = None
        self.student_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.trainer_user = None
        self.student_user = None
        self.challenge_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, token=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error details: {error_detail}")
                except:
                    print(f"   Response text: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test health endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "api/health",
            200
        )
        return success

    def test_register_trainer(self):
        """Test trainer registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        trainer_data = {
            "email": f"trainer_{timestamp}@fitcampus.com",
            "password": "TrainerPass123!",
            "name": f"Test Trainer {timestamp}",
            "role": "trainer"
        }
        
        success, response = self.run_test(
            "Register Trainer",
            "POST",
            "api/auth/register",
            200,
            data=trainer_data
        )
        
        if success:
            self.trainer_user = response
            print(f"   Trainer registered: {response.get('name')} ({response.get('email')})")
        
        return success, trainer_data

    def test_register_student(self):
        """Test student registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        student_data = {
            "email": f"student_{timestamp}@fitcampus.com",
            "password": "StudentPass123!",
            "name": f"Test Student {timestamp}",
            "role": "student"
        }
        
        success, response = self.run_test(
            "Register Student",
            "POST",
            "api/auth/register",
            200,
            data=student_data
        )
        
        if success:
            self.student_user = response
            print(f"   Student registered: {response.get('name')} ({response.get('email')})")
        
        return success, student_data

    def test_login_trainer(self, trainer_data):
        """Test trainer login"""
        login_data = {
            "email": trainer_data["email"],
            "password": trainer_data["password"]
        }
        
        success, response = self.run_test(
            "Login Trainer",
            "POST",
            "api/auth/login",
            200,
            data=login_data
        )
        
        if success and 'access_token' in response:
            self.trainer_token = response['access_token']
            print(f"   Trainer logged in successfully")
            return True
        return False

    def test_login_student(self, student_data):
        """Test student login"""
        login_data = {
            "email": student_data["email"],
            "password": student_data["password"]
        }
        
        success, response = self.run_test(
            "Login Student",
            "POST",
            "api/auth/login",
            200,
            data=login_data
        )
        
        if success and 'access_token' in response:
            self.student_token = response['access_token']
            print(f"   Student logged in successfully")
            return True
        return False

    def test_get_current_user(self, token, role):
        """Test getting current user info"""
        success, response = self.run_test(
            f"Get Current User ({role})",
            "GET",
            "api/auth/me",
            200,
            token=token
        )
        
        if success:
            print(f"   User info: {response.get('name')} - {response.get('role')}")
        
        return success

    def test_create_challenge(self):
        """Test creating a challenge as trainer"""
        if not self.trainer_token:
            print("❌ No trainer token available")
            return False
        
        start_date = datetime.now()
        end_date = start_date + timedelta(days=30)
        
        challenge_data = {
            "name": "5000 Steps Challenge",
            "description": "Walk 5000 steps daily for 30 days",
            "challenge_type": "steps",
            "goal_value": 150000,  # 5000 steps * 30 days
            "goal_unit": "steps",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        }
        
        success, response = self.run_test(
            "Create Challenge",
            "POST",
            "api/challenges",
            200,
            data=challenge_data,
            token=self.trainer_token
        )
        
        if success:
            self.challenge_id = response.get('challenge_id')
            print(f"   Challenge created: {response.get('name')} (ID: {self.challenge_id})")
        
        return success

    def test_get_challenges(self, token, role):
        """Test getting all challenges"""
        success, response = self.run_test(
            f"Get Challenges ({role})",
            "GET",
            "api/challenges",
            200,
            token=token
        )
        
        if success:
            print(f"   Found {len(response)} challenges")
            for challenge in response:
                print(f"     - {challenge.get('name')} ({challenge.get('participants_count')} participants)")
        
        return success

    def test_get_single_challenge(self, token, role):
        """Test getting a single challenge"""
        if not self.challenge_id:
            print("❌ No challenge ID available")
            return False
        
        success, response = self.run_test(
            f"Get Single Challenge ({role})",
            "GET",
            f"api/challenges/{self.challenge_id}",
            200,
            token=token
        )
        
        if success:
            print(f"   Challenge: {response.get('name')} - {response.get('participants_count')} participants")
        
        return success

    def test_log_progress(self):
        """Test logging progress as student"""
        if not self.student_token or not self.challenge_id:
            print("❌ Missing student token or challenge ID")
            return False
        
        progress_data = {
            "challenge_id": self.challenge_id,
            "value": 5200.0,
            "date": datetime.now().isoformat(),
            "notes": "Great walk in the park today!"
        }
        
        success, response = self.run_test(
            "Log Progress",
            "POST",
            "api/progress",
            200,
            data=progress_data,
            token=self.student_token
        )
        
        if success:
            print(f"   Progress logged: {response.get('value')} on {response.get('date')}")
        
        return success

    def test_get_user_progress(self):
        """Test getting user's progress for a challenge"""
        if not self.student_token or not self.challenge_id:
            print("❌ Missing student token or challenge ID")
            return False
        
        success, response = self.run_test(
            "Get User Progress",
            "GET",
            f"api/progress/{self.challenge_id}",
            200,
            token=self.student_token
        )
        
        if success:
            print(f"   Found {len(response)} progress entries")
            for entry in response:
                print(f"     - {entry.get('value')} on {entry.get('date')}")
        
        return success

    def test_get_leaderboard(self, token, role):
        """Test getting leaderboard for a challenge"""
        if not self.challenge_id:
            print("❌ No challenge ID available")
            return False
        
        success, response = self.run_test(
            f"Get Leaderboard ({role})",
            "GET",
            f"api/leaderboard/{self.challenge_id}",
            200,
            token=token
        )
        
        if success:
            print(f"   Leaderboard has {len(response)} participants")
            for entry in response:
                badges_str = ", ".join(entry.get('badges', []))
                print(f"     #{entry.get('rank')} {entry.get('name')} - {entry.get('total_progress')} ({entry.get('completion_percentage'):.1f}%) Badges: {badges_str}")
        
        return success

    def test_dashboard_stats(self, token, role):
        """Test getting dashboard stats"""
        success, response = self.run_test(
            f"Get Dashboard Stats ({role})",
            "GET",
            "api/dashboard/stats",
            200,
            token=token
        )
        
        if success:
            print(f"   Active challenges: {len(response.get('active_challenges', []))}")
            print(f"   Total progress entries: {response.get('total_progress_entries', 0)}")
            print(f"   User role: {response.get('user_role')}")
        
        return success

    def test_duplicate_email_registration(self, trainer_data):
        """Test that duplicate email registration fails"""
        success, response = self.run_test(
            "Duplicate Email Registration",
            "POST",
            "api/auth/register",
            400,  # Should fail with 400
            data=trainer_data
        )
        return success

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        invalid_data = {
            "email": "nonexistent@fitcampus.com",
            "password": "wrongpassword"
        }
        
        success, response = self.run_test(
            "Invalid Login",
            "POST",
            "api/auth/login",
            401,  # Should fail with 401
            data=invalid_data
        )
        return success

def main():
    print("🏃‍♂️ Starting FitCampus API Tests...")
    print("=" * 50)
    
    tester = FitCampusAPITester()
    
    # Test 1: Health Check
    if not tester.test_health_check():
        print("❌ Health check failed, stopping tests")
        return 1
    
    # Test 2: User Registration
    trainer_success, trainer_data = tester.test_register_trainer()
    if not trainer_success:
        print("❌ Trainer registration failed, stopping tests")
        return 1
    
    student_success, student_data = tester.test_register_student()
    if not student_success:
        print("❌ Student registration failed, stopping tests")
        return 1
    
    # Test 3: User Login
    if not tester.test_login_trainer(trainer_data):
        print("❌ Trainer login failed, stopping tests")
        return 1
    
    if not tester.test_login_student(student_data):
        print("❌ Student login failed, stopping tests")
        return 1
    
    # Test 4: Get Current User
    tester.test_get_current_user(tester.trainer_token, "trainer")
    tester.test_get_current_user(tester.student_token, "student")
    
    # Test 5: Challenge Management
    if not tester.test_create_challenge():
        print("❌ Challenge creation failed, stopping tests")
        return 1
    
    tester.test_get_challenges(tester.trainer_token, "trainer")
    tester.test_get_challenges(tester.student_token, "student")
    tester.test_get_single_challenge(tester.trainer_token, "trainer")
    tester.test_get_single_challenge(tester.student_token, "student")
    
    # Test 6: Progress Tracking
    if not tester.test_log_progress():
        print("❌ Progress logging failed")
    
    tester.test_get_user_progress()
    
    # Test 7: Leaderboard
    tester.test_get_leaderboard(tester.trainer_token, "trainer")
    tester.test_get_leaderboard(tester.student_token, "student")
    
    # Test 8: Dashboard Stats
    tester.test_dashboard_stats(tester.trainer_token, "trainer")
    tester.test_dashboard_stats(tester.student_token, "student")
    
    # Test 9: Error Cases
    tester.test_duplicate_email_registration(trainer_data)
    tester.test_invalid_login()
    
    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())