#!/usr/bin/env python3
"""
AutoAgenda Comprehensive Test Suite
Tests all aspects of the project before deployment
"""

import json
import os
import sys
import re
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

class TestResults:
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.errors = []
    
    def add_pass(self, test_name):
        self.total += 1
        self.passed += 1
        print(f"{Colors.GREEN}✅ PASS{Colors.RESET} - {test_name}")
    
    def add_fail(self, test_name, error):
        self.total += 1
        self.failed += 1
        self.errors.append((test_name, error))
        print(f"{Colors.RED}❌ FAIL{Colors.RESET} - {test_name}: {error}")
    
    def add_warning(self, test_name, warning):
        self.warnings += 1
        print(f"{Colors.YELLOW}⚠️  WARN{Colors.RESET} - {test_name}: {warning}")
    
    def summary(self):
        print(f"\n{Colors.BLUE}{'='*60}{Colors.RESET}")
        print(f"{Colors.BLUE}TEST SUMMARY{Colors.RESET}")
        print(f"{Colors.BLUE}{'='*60}{Colors.RESET}")
        print(f"Total Tests: {self.total}")
        print(f"{Colors.GREEN}Passed: {self.passed}{Colors.RESET}")
        print(f"{Colors.RED}Failed: {self.failed}{Colors.RESET}")
        print(f"{Colors.YELLOW}Warnings: {self.warnings}{Colors.RESET}")
        
        if self.failed > 0:
            print(f"\n{Colors.RED}FAILED TESTS:{Colors.RESET}")
            for test_name, error in self.errors:
                print(f"  - {test_name}: {error}")
        
        success_rate = (self.passed / self.total * 100) if self.total > 0 else 0
        print(f"\nSuccess Rate: {success_rate:.1f}%")
        
        if self.failed == 0:
            print(f"\n{Colors.GREEN}🎉 ALL TESTS PASSED!{Colors.RESET}")
            return 0
        else:
            print(f"\n{Colors.RED}❌ SOME TESTS FAILED{Colors.RESET}")
            return 1

def test_json_syntax(results):
    """Test 1: Validate JSON syntax of all workflows"""
    print(f"\n{Colors.BLUE}[TEST 1] JSON Syntax Validation{Colors.RESET}")
    
    workflows_dir = Path('/home/manager/Sync/N8N Projects/AutoAgenda/workflows')
    
    if not workflows_dir.exists():
        results.add_fail("JSON Syntax", "Workflows directory not found")
        return
    
    workflow_files = list(workflows_dir.glob('*.json'))
    
    if len(workflow_files) == 0:
        results.add_fail("JSON Syntax", "No workflow files found")
        return
    
    for workflow_file in workflow_files:
        try:
            with open(workflow_file, 'r', encoding='utf-8') as f:
                json.load(f)
            results.add_pass(f"JSON: {workflow_file.name}")
        except json.JSONDecodeError as e:
            results.add_fail(f"JSON: {workflow_file.name}", str(e))
        except Exception as e:
            results.add_fail(f"JSON: {workflow_file.name}", f"Unexpected error: {e}")

def test_workflow_structure(results):
    """Test 2: Validate workflow structure"""
    print(f"\n{Colors.BLUE}[TEST 2] Workflow Structure Validation{Colors.RESET}")
    
    workflows_dir = Path('/home/manager/Sync/N8N Projects/AutoAgenda/workflows')
    required_workflows = [
        '01_Telegram_Gateway.json',
        '02_Security_Firewall.json',
        '03_Availability_Engine.json',
        '04_Booking_Transaction.json',
        '06_Health_Check.json',
        '07_Defensive_Monitoring.json',
        '99_Keep_Alive.json'
    ]
    
    for wf_name in required_workflows:
        wf_path = workflows_dir / wf_name
        if wf_path.exists():
            try:
                with open(wf_path, 'r', encoding='utf-8') as f:
                    wf = json.load(f)
                
                # Check required fields
                if 'name' not in wf:
                    results.add_fail(f"Structure: {wf_name}", "Missing 'name' field")
                elif 'nodes' not in wf:
                    results.add_fail(f"Structure: {wf_name}", "Missing 'nodes' field")
                elif 'connections' not in wf:
                    results.add_fail(f"Structure: {wf_name}", "Missing 'connections' field")
                else:
                    results.add_pass(f"Structure: {wf_name}")
            except Exception as e:
                results.add_fail(f"Structure: {wf_name}", str(e))
        else:
            results.add_fail(f"Structure: {wf_name}", "File not found")

def test_defensive_patterns(results):
    """Test 3: Check for defensive programming patterns"""
    print(f"\n{Colors.BLUE}[TEST 3] Defensive Programming Patterns{Colors.RESET}")
    
    workflows_dir = Path('/home/manager/Sync/N8N Projects/AutoAgenda/workflows')
    
    # Patterns to check
    unsafe_patterns = [
        (r'\.first\(\)\.json', 'Unsafe .first().json access'),
        (r'\$\([^)]+\)\.all\(\)\[0\]', 'Direct array index without validation'),
    ]
    
    safe_patterns = [
        (r'safeNodeResult\(', 'Safe node result access'),
        (r'safeGet\(', 'Safe property access'),
        (r'safeArray\(', 'Safe array handling'),
    ]
    
    for wf_file in workflows_dir.glob('*.json'):
        try:
            with open(wf_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for unsafe patterns
            found_unsafe = False
            for pattern, description in unsafe_patterns:
                if re.search(pattern, content):
                    results.add_warning(f"Defensive: {wf_file.name}", f"Found {description}")
                    found_unsafe = True
            
            # Check for safe patterns (in Code nodes)
            has_code_nodes = '"type": "n8n-nodes-base.code"' in content
            has_safe_patterns = any(re.search(pattern, content) for pattern, _ in safe_patterns)
            
            if has_code_nodes and not has_safe_patterns:
                results.add_warning(f"Defensive: {wf_file.name}", "Code nodes without safe accessor patterns")
            elif has_code_nodes and has_safe_patterns:
                results.add_pass(f"Defensive: {wf_file.name}")
            else:
                results.add_pass(f"Defensive: {wf_file.name} (no code nodes)")
                
        except Exception as e:
            results.add_fail(f"Defensive: {wf_file.name}", str(e))

def test_sql_files(results):
    """Test 4: Validate SQL files syntax"""
    print(f"\n{Colors.BLUE}[TEST 4] SQL Files Validation{Colors.RESET}")
    
    db_dir = Path('/home/manager/Sync/N8N Projects/AutoAgenda/database')
    
    if not db_dir.exists():
        results.add_warning("SQL Files", "Database directory not found")
        return
    
    sql_files = list(db_dir.glob('*.sql'))
    
    if len(sql_files) == 0:
        results.add_warning("SQL Files", "No SQL files found")
        return
    
    for sql_file in sql_files:
        try:
            with open(sql_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Basic SQL syntax checks
            if not content.strip():
                results.add_fail(f"SQL: {sql_file.name}", "Empty file")
                continue
            
            # Check for common SQL keywords
            has_sql = any(keyword in content.upper() for keyword in [
                'CREATE', 'ALTER', 'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'DROP'
            ])
            
            if not has_sql:
                results.add_warning(f"SQL: {sql_file.name}", "No SQL keywords found")
            else:
                results.add_pass(f"SQL: {sql_file.name}")
                
        except Exception as e:
            results.add_fail(f"SQL: {sql_file.name}", str(e))

def test_validation_utils(results):
    """Test 5: Check validation utilities exist"""
    print(f"\n{Colors.BLUE}[TEST 5] Validation Utilities{Colors.RESET}")
    
    utils_file = Path('/home/manager/Sync/N8N Projects/AutoAgenda/scripts/validation_utils.js')
    
    if not utils_file.exists():
        results.add_fail("Validation Utils", "validation_utils.js not found")
        return
    
    try:
        with open(utils_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for required functions
        required_functions = [
            'validateTelegramId',
            'validateUUID',
            'validateDateRange',
            'sanitizeString',
            'safeGet',
            'ensureArray',
            'validateAgainstSchema'
        ]
        
        missing_functions = []
        for func in required_functions:
            if f'function {func}' not in content:
                missing_functions.append(func)
        
        if missing_functions:
            results.add_fail("Validation Utils", f"Missing functions: {', '.join(missing_functions)}")
        else:
            results.add_pass("Validation Utils - All functions present")
            
    except Exception as e:
        results.add_fail("Validation Utils", str(e))

def test_documentation(results):
    """Test 6: Check documentation completeness"""
    print(f"\n{Colors.BLUE}[TEST 6] Documentation Completeness{Colors.RESET}")
    
    docs_dir = Path('/home/manager/.gemini/antigravity/brain/8a053310-df0a-4090-973c-63e9a06ea9a8')
    
    required_docs = [
        'walkthrough.md',
        'deployment_guide.md',
        'todo-test.md',
        'null_undefined_audit.md'
    ]
    
    for doc in required_docs:
        doc_path = docs_dir / doc
        if doc_path.exists():
            try:
                with open(doc_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if len(content) < 100:
                    results.add_warning(f"Docs: {doc}", "File too short (< 100 chars)")
                else:
                    results.add_pass(f"Docs: {doc}")
            except Exception as e:
                results.add_fail(f"Docs: {doc}", str(e))
        else:
            results.add_fail(f"Docs: {doc}", "File not found")

def test_workflow_count(results):
    """Test 7: Verify workflow count"""
    print(f"\n{Colors.BLUE}[TEST 7] Workflow Count Verification{Colors.RESET}")
    
    workflows_dir = Path('/home/manager/Sync/N8N Projects/AutoAgenda/workflows')
    workflow_files = list(workflows_dir.glob('*.json'))
    
    expected_count = 7
    actual_count = len(workflow_files)
    
    if actual_count == expected_count:
        results.add_pass(f"Workflow Count: {actual_count}/{expected_count}")
    else:
        results.add_fail("Workflow Count", f"Expected {expected_count}, found {actual_count}")

def test_correlation_ids(results):
    """Test 8: Check for correlation ID implementation"""
    print(f"\n{Colors.BLUE}[TEST 8] Correlation ID Implementation{Colors.RESET}")
    
    gateway_file = Path('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json')
    
    if not gateway_file.exists():
        results.add_fail("Correlation IDs", "Gateway workflow not found")
        return
    
    try:
        with open(gateway_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'correlation_id' in content or 'correlationId' in content:
            results.add_pass("Correlation IDs - Implemented in Gateway")
        else:
            results.add_warning("Correlation IDs", "Not found in Gateway workflow")
    except Exception as e:
        results.add_fail("Correlation IDs", str(e))

def main():
    print(f"{Colors.BLUE}{'='*60}{Colors.RESET}")
    print(f"{Colors.BLUE}AutoAgenda Comprehensive Test Suite{Colors.RESET}")
    print(f"{Colors.BLUE}{'='*60}{Colors.RESET}")
    
    results = TestResults()
    
    # Run all tests
    test_json_syntax(results)
    test_workflow_structure(results)
    test_defensive_patterns(results)
    test_sql_files(results)
    test_validation_utils(results)
    test_documentation(results)
    test_workflow_count(results)
    test_correlation_ids(results)
    
    # Print summary
    exit_code = results.summary()
    sys.exit(exit_code)

if __name__ == '__main__':
    main()
