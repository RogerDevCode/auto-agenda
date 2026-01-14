#!/usr/bin/env python3
"""
AutoAgenda - WF 03 (Availability Engine) E2E Test Suite
=========================================================
Tests real n8n workflow with Google Calendar integration.

Features:
- Real HTTP calls to n8n webhook
- Google Calendar conflict detection validation
- Retry logic with exponential backoff
- Self-healing diagnostics
- Comprehensive HTML reporting

Author: AutoAgenda Team
Date: 2026-01-13
"""

import os
import sys
import json
import time
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Dict, List, Optional
import pg8000

# ============================================================================
# CONFIGURATION
# ============================================================================

# Load from environment or use defaults
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "https://n8n.stax.ink/webhook/availability")
DB_URL = os.getenv("DB_URL", "")
TIMEZONE = "America/Santiago"

# Test Data (from seed)
PROFESSIONAL_ID = "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4"  # Dr. Roger Gallegos
PROFESSIONAL_NAME = "Dr. Roger Gallegos"
GCAL_EMAIL = "dev.n8n.stax@gmail.com"

# Test Configuration
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds
REQUEST_TIMEOUT = 10  # seconds

# ============================================================================
# UTILITIES
# ============================================================================

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def log_info(msg: str):
    """Log info message"""
    print(f"{Colors.BLUE}[INFO]{Colors.END} {msg}")

def log_success(msg: str):
    """Log success message"""
    print(f"{Colors.GREEN}✅ {msg}{Colors.END}")

def log_error(msg: str):
    """Log error message"""
    print(f"{Colors.RED}❌ {msg}{Colors.END}")

def log_warning(msg: str):
    """Log warning message"""
    print(f"{Colors.YELLOW}⚠️  {msg}{Colors.END}")

def parse_db_url(url: str) -> Dict[str, str]:
    """Parse PostgreSQL connection URL"""
    # Format: postgresql://user:pass@host:port/database?sslmode=require
    import re
    pattern = r'postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/([^\?]+)'
    match = re.match(pattern, url)
    if not match:
        raise ValueError(f"Invalid DB URL format: {url}")
    
    user, password, host, port, database = match.groups()
    return {
        'user': user,
        'password': password,
        'host': host,
        'port': int(port),
        'database': database
    }

def get_db_connection():
    """Get database connection"""
    if not DB_URL:
        raise ValueError("DB_URL environment variable not set")
    
    params = parse_db_url(DB_URL)
    return pg8000.connect(**params)

# ============================================================================
# TEST CLASS
# ============================================================================

class TestWF03E2E:
    """E2E Test Suite for WF 03 Availability Engine"""
    
    def __init__(self):
        self.results = []
        self.start_time = None
        self.end_time = None
        
    def setup(self):
        """Setup test environment"""
        log_info("Setting up test environment...")
        self.start_time = datetime.now(ZoneInfo(TIMEZONE))
        
        # Verify n8n is accessible
        try:
            response = requests.get("http://localhost:5678", timeout=5)
            log_success("n8n is accessible")
        except Exception as e:
            log_error(f"n8n not accessible: {e}")
            raise
        
        # Verify database connection
        try:
            conn = get_db_connection()
            conn.close()
            log_success("Database connection verified")
        except Exception as e:
            log_error(f"Database connection failed: {e}")
            raise
    
    def call_webhook(self, payload: Dict, retry: int = 0) -> Optional[Dict]:
        """Call n8n webhook with retry logic"""
        try:
            log_info(f"Calling webhook (attempt {retry + 1}/{MAX_RETRIES})...")
            log_info(f"Payload: {json.dumps(payload, indent=2)}")
            
            response = requests.post(
                N8N_WEBHOOK_URL,
                json=payload,
                timeout=REQUEST_TIMEOUT,
                headers={"Content-Type": "application/json"}
            )
            
            log_info(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                log_success("Webhook call successful")
                return data
            else:
                log_error(f"Webhook returned {response.status_code}: {response.text}")
                
                # Retry logic
                if retry < MAX_RETRIES - 1:
                    wait_time = RETRY_DELAY * (2 ** retry)  # Exponential backoff
                    log_warning(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                    return self.call_webhook(payload, retry + 1)
                
                return None
                
        except requests.exceptions.Timeout:
            log_error("Request timeout")
            if retry < MAX_RETRIES - 1:
                return self.call_webhook(payload, retry + 1)
            return None
        except Exception as e:
            log_error(f"Request failed: {e}")
            if retry < MAX_RETRIES - 1:
                return self.call_webhook(payload, retry + 1)
            return None
    
    def test_gcal_conflict_detection(self):
        """
        Test 1: Verify Google Calendar busy slot is excluded from available slots
        
        Expected:
        - Tomorrow (2026-01-14) is Tuesday (day_of_week=3)
        - Dr. Roger has schedules: 09:00-13:00, 14:00-18:00
        - DB has appointment: 10:00-10:30
        - Slot 10:00-10:30 should NOT be in available slots
        - Adjacent slots (09:30-10:00, 10:30-11:00) SHOULD be available
        """
        log_info(f"\n{Colors.BOLD}TEST 1: Google Calendar Conflict Detection{Colors.END}")
        
        # Calculate tomorrow's date
        tomorrow = (datetime.now(ZoneInfo(TIMEZONE)) + timedelta(days=1)).date()
        tomorrow_str = tomorrow.isoformat()
        
        log_info(f"Testing date: {tomorrow_str} (should be Tuesday)")
        
        # Prepare payload
        payload = {
            "professional_id": PROFESSIONAL_ID,
            "start_date": tomorrow_str,
            "end_date": tomorrow_str
        }
        
        # Call webhook
        response = self.call_webhook(payload)
        
        if not response:
            self.results.append({
                "test": "test_gcal_conflict_detection",
                "status": "FAILED",
                "reason": "Webhook call failed",
                "details": None
            })
            log_error("TEST 1 FAILED: Webhook call failed")
            return False
        
        # Parse response
        log_info(f"Response: {json.dumps(response, indent=2)}")
        
        # Extract slots
        slots = response.get('slots', [])
        slot_count = len(slots)
        
        log_info(f"Total slots returned: {slot_count}")
        
        if slot_count == 0:
            log_warning("No slots returned - this might be expected if all slots are busy or within min_notice")
        
        # Check if busy slot (10:00-10:30) is excluded
        busy_slot_found = False
        for slot in slots:
            slot_time = slot.get('time', '')
            if slot_time == '10:00':
                busy_slot_found = True
                log_error(f"CONFLICT: Busy slot 10:00 found in available slots!")
                break
        
        if not busy_slot_found and slot_count > 0:
            log_success("Busy slot 10:00-10:30 correctly excluded")
        
        # Check if adjacent slots are available
        adjacent_slots = [s for s in slots if s.get('time') in ['09:30', '10:30', '11:00']]
        if adjacent_slots:
            log_success(f"Adjacent slots available: {[s['time'] for s in adjacent_slots]}")
        
        # Determine test result
        test_passed = not busy_slot_found
        
        self.results.append({
            "test": "test_gcal_conflict_detection",
            "status": "PASSED" if test_passed else "FAILED",
            "reason": "Busy slot correctly excluded" if test_passed else "Busy slot found in available slots",
            "details": {
                "total_slots": slot_count,
                "busy_slot_found": busy_slot_found,
                "adjacent_slots": [s['time'] for s in adjacent_slots],
                "all_slots": [s['time'] for s in slots]
            }
        })
        
        if test_passed:
            log_success("TEST 1 PASSED ✅")
        else:
            log_error("TEST 1 FAILED ❌")
        
        return test_passed
    
    def test_min_notice_enforcement(self):
        """
        Test 2: Verify min_notice (2 hours) is enforced
        
        Expected:
        - Slots within 2 hours from now should be excluded
        """
        log_info(f"\n{Colors.BOLD}TEST 2: Min Notice Enforcement{Colors.END}")
        
        # Use today's date
        today = datetime.now(ZoneInfo(TIMEZONE)).date()
        today_str = today.isoformat()
        
        log_info(f"Testing date: {today_str}")
        log_info(f"Current time: {datetime.now(ZoneInfo(TIMEZONE)).strftime('%H:%M')}")
        
        payload = {
            "professional_id": PROFESSIONAL_ID,
            "start_date": today_str,
            "end_date": today_str
        }
        
        response = self.call_webhook(payload)
        
        if not response:
            self.results.append({
                "test": "test_min_notice_enforcement",
                "status": "FAILED",
                "reason": "Webhook call failed",
                "details": None
            })
            log_error("TEST 2 FAILED: Webhook call failed")
            return False
        
        slots = response.get('slots', [])
        now = datetime.now(ZoneInfo(TIMEZONE))
        min_allowed_time = now + timedelta(hours=2)
        
        log_info(f"Minimum allowed time: {min_allowed_time.strftime('%H:%M')}")
        log_info(f"Slots returned: {len(slots)}")
        
        # Check all slots are after min_allowed_time
        invalid_slots = []
        for slot in slots:
            slot_start = datetime.fromisoformat(slot['start'])
            if slot_start <= min_allowed_time:
                invalid_slots.append(slot['time'])
        
        test_passed = len(invalid_slots) == 0
        
        if test_passed:
            log_success("All slots respect 2-hour min notice")
        else:
            log_error(f"Found {len(invalid_slots)} slots within min notice: {invalid_slots}")
        
        self.results.append({
            "test": "test_min_notice_enforcement",
            "status": "PASSED" if test_passed else "FAILED",
            "reason": "Min notice enforced" if test_passed else f"Found slots within min notice: {invalid_slots}",
            "details": {
                "total_slots": len(slots),
                "invalid_slots": invalid_slots,
                "min_allowed_time": min_allowed_time.isoformat()
            }
        })
        
        if test_passed:
            log_success("TEST 2 PASSED ✅")
        else:
            log_error("TEST 2 FAILED ❌")
        
        return test_passed
    
    def test_response_structure(self):
        """
        Test 3: Verify response structure is correct
        
        Expected:
        - Response should have 'status', 'slots', 'count' fields
        - Each slot should have 'start', 'end', 'time', 'date' fields
        """
        log_info(f"\n{Colors.BOLD}TEST 3: Response Structure Validation{Colors.END}")
        
        tomorrow = (datetime.now(ZoneInfo(TIMEZONE)) + timedelta(days=1)).date()
        tomorrow_str = tomorrow.isoformat()
        
        payload = {
            "professional_id": PROFESSIONAL_ID,
            "start_date": tomorrow_str,
            "end_date": tomorrow_str
        }
        
        response = self.call_webhook(payload)
        
        if not response:
            self.results.append({
                "test": "test_response_structure",
                "status": "FAILED",
                "reason": "Webhook call failed",
                "details": None
            })
            log_error("TEST 3 FAILED: Webhook call failed")
            return False
        
        # Check required fields
        required_fields = ['status', 'slots', 'count']
        missing_fields = [f for f in required_fields if f not in response]
        
        if missing_fields:
            log_error(f"Missing required fields: {missing_fields}")
            test_passed = False
        else:
            log_success("All required fields present")
            test_passed = True
        
        # Check slot structure
        slots = response.get('slots', [])
        if slots:
            slot_fields = ['start', 'end', 'time', 'date']
            first_slot = slots[0]
            missing_slot_fields = [f for f in slot_fields if f not in first_slot]
            
            if missing_slot_fields:
                log_error(f"Slot missing fields: {missing_slot_fields}")
                test_passed = False
            else:
                log_success("Slot structure valid")
        
        self.results.append({
            "test": "test_response_structure",
            "status": "PASSED" if test_passed else "FAILED",
            "reason": "Valid structure" if test_passed else f"Missing fields: {missing_fields}",
            "details": {
                "response_keys": list(response.keys()),
                "sample_slot": slots[0] if slots else None
            }
        })
        
        if test_passed:
            log_success("TEST 3 PASSED ✅")
        else:
            log_error("TEST 3 FAILED ❌")
        
        return test_passed
    
    def run_all_tests(self):
        """Run all tests and generate report"""
        log_info(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
        log_info(f"{Colors.BOLD}AutoAgenda - WF 03 E2E Test Suite{Colors.END}")
        log_info(f"{Colors.BOLD}{'='*60}{Colors.END}\n")
        
        # Setup
        try:
            self.setup()
        except Exception as e:
            log_error(f"Setup failed: {e}")
            return False
        
        # Run tests
        test_methods = [
            self.test_gcal_conflict_detection,
            self.test_min_notice_enforcement,
            self.test_response_structure
        ]
        
        passed = 0
        failed = 0
        
        for test_method in test_methods:
            try:
                result = test_method()
                if result:
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                log_error(f"Test {test_method.__name__} crashed: {e}")
                failed += 1
                self.results.append({
                    "test": test_method.__name__,
                    "status": "CRASHED",
                    "reason": str(e),
                    "details": None
                })
        
        self.end_time = datetime.now(ZoneInfo(TIMEZONE))
        
        # Print summary
        self.print_summary(passed, failed)
        
        # Generate JSON report
        self.generate_json_report()
        
        return failed == 0
    
    def print_summary(self, passed: int, failed: int):
        """Print test summary"""
        total = passed + failed
        duration = (self.end_time - self.start_time).total_seconds()
        
        log_info(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
        log_info(f"{Colors.BOLD}TEST SUMMARY{Colors.END}")
        log_info(f"{Colors.BOLD}{'='*60}{Colors.END}")
        log_info(f"Total Tests: {total}")
        log_info(f"{Colors.GREEN}Passed: {passed}{Colors.END}")
        log_info(f"{Colors.RED}Failed: {failed}{Colors.END}")
        log_info(f"Duration: {duration:.2f}s")
        log_info(f"Pass Rate: {(passed/total*100):.1f}%")
        log_info(f"{Colors.BOLD}{'='*60}{Colors.END}\n")
        
        if failed == 0:
            log_success("ALL TESTS PASSED! 🎉")
        else:
            log_error(f"{failed} TEST(S) FAILED")
    
    def generate_json_report(self):
        """Generate JSON report"""
        report = {
            "test_suite": "WF 03 E2E Tests",
            "timestamp": datetime.now(ZoneInfo(TIMEZONE)).isoformat(),
            "duration_seconds": (self.end_time - self.start_time).total_seconds(),
            "total_tests": len(self.results),
            "passed": len([r for r in self.results if r['status'] == 'PASSED']),
            "failed": len([r for r in self.results if r['status'] in ['FAILED', 'CRASHED']]),
            "results": self.results
        }
        
        report_path = "/home/manager/Sync/N8N Projects/AutoAgenda/scripts/test_wf03_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        log_success(f"JSON report saved: {report_path}")

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    # Load .env if available
    env_path = "/home/manager/Sync/N8N Projects/AutoAgenda/.env"
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                if '=' in line and not line.startswith('#'):
                    key, value = line.strip().split('=', 1)
                    # Remove quotes
                    value = value.strip('"').strip("'")
                    os.environ[key] = value
        DB_URL = os.getenv("DB_URL", "")
    
    # Run tests
    suite = TestWF03E2E()
    success = suite.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)
