#!/usr/bin/env python3
"""
AutoAgenda - WF 03 Diagnostic Tool
===================================
Self-healing diagnostic script for troubleshooting WF 03 failures.

Checks:
- n8n container status
- Webhook accessibility
- Database connectivity
- Google Calendar API (if possible)
- Recent workflow execution logs

Author: AutoAgenda Team
Date: 2026-01-13
"""

import os
import sys
import json
import subprocess
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

# ============================================================================
# CONFIGURATION
# ============================================================================

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook-test/availability")
DB_URL = os.getenv("DB_URL", "")
TIMEZONE = "America/Santiago"

# ============================================================================
# DIAGNOSTIC FUNCTIONS
# ============================================================================

def check_n8n_container():
    """Check if n8n container is running"""
    print("🔍 Checking n8n container status...")
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=n8n", "--format", "{{.Names}}\t{{.Status}}"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0 and "n8n" in result.stdout:
            print(f"✅ n8n container is running: {result.stdout.strip()}")
            return {"status": "RUNNING", "details": result.stdout.strip()}
        else:
            print("❌ n8n container not found or not running")
            return {"status": "NOT_RUNNING", "details": None}
    except Exception as e:
        print(f"❌ Error checking container: {e}")
        return {"status": "ERROR", "details": str(e)}

def check_webhook_accessibility():
    """Check if webhook is accessible"""
    print("\n🔍 Checking webhook accessibility...")
    try:
        # Try a simple GET to see if endpoint responds
        response = requests.get(N8N_WEBHOOK_URL, timeout=5)
        print(f"✅ Webhook endpoint accessible (status: {response.status_code})")
        return {"status": "ACCESSIBLE", "http_code": response.status_code}
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to webhook - connection refused")
        return {"status": "CONNECTION_REFUSED", "details": "Check if n8n is running on port 5678"}
    except requests.exceptions.Timeout:
        print("❌ Webhook timeout")
        return {"status": "TIMEOUT", "details": "n8n may be overloaded"}
    except Exception as e:
        print(f"❌ Error accessing webhook: {e}")
        return {"status": "ERROR", "details": str(e)}

def check_database_connection():
    """Check database connectivity"""
    print("\n🔍 Checking database connection...")
    try:
        import pg8000
        import re
        
        if not DB_URL:
            print("❌ DB_URL not set in environment")
            return {"status": "NO_URL", "details": "DB_URL environment variable missing"}
        
        # Parse DB URL
        pattern = r'postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/([^\?]+)'
        match = re.match(pattern, DB_URL)
        if not match:
            print("❌ Invalid DB_URL format")
            return {"status": "INVALID_URL", "details": DB_URL}
        
        user, password, host, port, database = match.groups()
        
        # Try connection
        conn = pg8000.connect(
            user=user,
            password=password,
            host=host,
            port=int(port),
            database=database,
            timeout=5
        )
        
        # Test query
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM professionals WHERE deleted_at IS NULL")
        count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        print(f"✅ Database connected successfully ({count} active professionals)")
        return {"status": "CONNECTED", "professional_count": count}
        
    except ImportError:
        print("❌ pg8000 not installed")
        return {"status": "MISSING_DEPENDENCY", "details": "pip install pg8000"}
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return {"status": "CONNECTION_FAILED", "details": str(e)}

def check_workflow_active():
    """Check if WF 03 is active in n8n"""
    print("\n🔍 Checking workflow status...")
    print("⚠️  Cannot check workflow status via API (requires n8n API key)")
    print("   Manual check: Open http://localhost:5678 and verify WF 03 is active")
    return {"status": "MANUAL_CHECK_REQUIRED"}

def check_google_calendar_credentials():
    """Check Google Calendar credentials"""
    print("\n🔍 Checking Google Calendar credentials...")
    print("⚠️  Cannot validate GCal credentials from external script")
    print("   Manual check:")
    print("   1. Open http://localhost:5678")
    print("   2. Go to Credentials")
    print("   3. Verify 'Google Calendar account' is connected")
    print("   4. Test connection if possible")
    return {"status": "MANUAL_CHECK_REQUIRED"}

def generate_diagnostic_report():
    """Generate comprehensive diagnostic report"""
    print("\n" + "="*60)
    print("AutoAgenda - WF 03 Diagnostic Report")
    print("="*60 + "\n")
    
    diagnostics = {
        "timestamp": datetime.now(ZoneInfo(TIMEZONE)).isoformat(),
        "checks": {}
    }
    
    # Run all checks
    diagnostics["checks"]["n8n_container"] = check_n8n_container()
    diagnostics["checks"]["webhook"] = check_webhook_accessibility()
    diagnostics["checks"]["database"] = check_database_connection()
    diagnostics["checks"]["workflow_status"] = check_workflow_active()
    diagnostics["checks"]["gcal_credentials"] = check_google_calendar_credentials()
    
    # Determine overall status
    critical_checks = ["n8n_container", "webhook", "database"]
    failed_checks = [
        name for name, result in diagnostics["checks"].items()
        if name in critical_checks and result.get("status") not in ["RUNNING", "ACCESSIBLE", "CONNECTED"]
    ]
    
    if failed_checks:
        diagnostics["overall_status"] = "FAILED"
        diagnostics["failed_checks"] = failed_checks
    else:
        diagnostics["overall_status"] = "HEALTHY"
        diagnostics["failed_checks"] = []
    
    # Save report
    report_path = "/home/manager/Sync/N8N Projects/AutoAgenda/scripts/diagnostic_report.json"
    with open(report_path, 'w') as f:
        json.dump(diagnostics, f, indent=2)
    
    # Print summary
    print("\n" + "="*60)
    print("DIAGNOSTIC SUMMARY")
    print("="*60)
    
    if diagnostics["overall_status"] == "HEALTHY":
        print("✅ All critical systems are healthy")
        print("\nIf tests are still failing, check:")
        print("  - Google Calendar has the expected busy event")
        print("  - Professional schedules are configured correctly")
        print("  - Workflow logic in WF 03 Code nodes")
    else:
        print(f"❌ {len(failed_checks)} critical check(s) failed:")
        for check in failed_checks:
            print(f"   - {check}")
        print("\nRecommended actions:")
        
        if "n8n_container" in failed_checks:
            print("  1. Start n8n: docker-compose up -d")
        if "webhook" in failed_checks:
            print("  2. Verify WF 03 is active in n8n UI")
        if "database" in failed_checks:
            print("  3. Check DB_URL in .env file")
    
    print(f"\n📊 Full report saved: {report_path}")
    print("="*60 + "\n")
    
    return diagnostics

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    # Load .env
    env_path = "/home/manager/Sync/N8N Projects/AutoAgenda/.env"
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                if '=' in line and not line.startswith('#'):
                    key, value = line.strip().split('=', 1)
                    value = value.strip('"').strip("'")
                    os.environ[key] = value
        DB_URL = os.getenv("DB_URL", "")
    
    # Run diagnostics
    report = generate_diagnostic_report()
    
    # Exit with appropriate code
    sys.exit(0 if report["overall_status"] == "HEALTHY" else 1)
