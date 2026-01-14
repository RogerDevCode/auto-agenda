#!/bin/bash
# ============================================================================
# AutoAgenda - WF 03 Production Mode Activator
# ============================================================================
# Re-imports WF 03 with production webhook configuration
# ============================================================================

set -e

echo "🔧 AutoAgenda - Activating WF 03 Production Mode"
echo "================================================"
echo ""

# Check if n8n is running
if ! docker ps | grep -q "n8n"; then
    echo "❌ ERROR: n8n container not running"
    exit 1
fi

echo "✅ n8n is running"
echo ""

echo "📋 MANUAL STEPS REQUIRED:"
echo ""
echo "1. Open n8n UI: http://localhost:5678"
echo "2. Go to Workflows → 03_Availability_Engine"
echo "3. Click the '...' menu → Delete workflow"
echo "4. Click 'Import from File'"
echo "5. Select: workflows/03_Availability_Engine.json"
echo "6. Activate the workflow (toggle Active switch)"
echo ""
echo "🔗 New webhook URL will be:"
echo "   http://localhost:5678/webhook/availability"
echo ""
echo "⚠️  Note: Path changed from /webhook-test/ to /webhook/"
echo "   This is PRODUCTION mode (unlimited calls)"
echo ""
echo "After re-import, run tests:"
echo "   ./scripts/run_wf03_tests.sh"
echo ""
echo "================================================"
