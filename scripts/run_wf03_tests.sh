#!/bin/bash
# ============================================================================
# AutoAgenda - WF 03 Test Runner
# ============================================================================
# Executes E2E tests for Availability Engine with proper environment setup
# ============================================================================

set -e

echo "🧪 AutoAgenda - WF 03 E2E Test Suite"
echo "======================================"
echo ""

# Navigate to project root
cd "$(dirname "$0")/.."

# Check if n8n is running
echo "🔍 Checking n8n status..."
if ! docker ps | grep -q "n8n"; then
    echo "❌ ERROR: n8n container not running"
    echo "   Start n8n with: docker-compose up -d"
    exit 1
fi
echo "✅ n8n is running"
echo ""

# Activate Python virtual environment
echo "🐍 Activating Python environment..."
if [ -d "db_keepalive/bin" ]; then
    source db_keepalive/bin/activate
    echo "✅ Virtual environment activated"
else
    echo "⚠️  Virtual environment not found, using system Python"
fi
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q requests pg8000 python-dotenv 2>/dev/null || true
echo "✅ Dependencies installed"
echo ""

# Run tests
echo "🚀 Running tests..."
echo ""
python3 scripts/test_wf03_e2e_gcal.py

# Capture exit code
TEST_EXIT_CODE=$?

echo ""
echo "======================================"

if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo "✅ All tests passed!"
    echo ""
    echo "📊 Report saved: scripts/test_wf03_report.json"
else
    echo "❌ Some tests failed"
    echo ""
    echo "📊 Report saved: scripts/test_wf03_report.json"
    echo "🔧 Run diagnostics: python3 scripts/diagnose_wf03.py"
fi

echo "======================================"

exit $TEST_EXIT_CODE
