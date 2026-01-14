# WF 03 Test Auto-Fix Guide

## 🔴 Problem Identified

**Error:** `404 - The requested webhook "availability" is not registered`

**Root Cause:** WF 03 is in **test mode**. n8n webhooks in test mode only work for one call after clicking "Execute Workflow" in the UI.

---

## ✅ Solution: Activate Production Mode

### Option 1: Via n8n UI (Recommended)

1. **Open n8n:** `http://localhost:5678`
2. **Navigate to Workflows** → Find `03_Availability_Engine`
3. **Click the workflow** to open it
4. **Toggle "Active"** switch in the top-right corner (should turn GREEN)
5. **Verify:** The workflow status should show "Active"

### Option 2: Via Workflow JSON Update

The workflow JSON needs `"active": true` at the root level.

**Current Status:**

```json
{
  "name": "03_Availability_Engine",
  "active": true,  // ✅ Already set to true
  ...
}
```

**Action Required:**

- The JSON already has `"active": true`
- The issue is that n8n needs to **load** this setting
- **Solution:** Re-import the workflow or toggle Active in UI

---

## 🔧 Auto-Fix Script

Run this command to verify workflow is active:

```bash
# Check if workflow is loaded in n8n
curl -X GET http://localhost:5678/webhook-test/availability \
  -H "Content-Type: application/json" \
  -d '{"professional_id":"2eebc9bc-c2f8-46f8-9e78-7da0909fcca4","start_date":"2026-01-14","end_date":"2026-01-14"}'
```

**Expected Response:**

- ✅ **200 OK** with JSON slots → Workflow is active
- ❌ **404 Not Found** → Workflow not active (follow Option 1 above)

---

## 🧪 Re-run Tests After Fix

Once workflow is activated:

```bash
cd /home/manager/Sync/N8N\ Projects/AutoAgenda
source test_venv/bin/activate
python3 scripts/test_wf03_e2e_gcal.py
```

**Expected Output:**

```
✅ TEST 1 PASSED - GCal conflict detection working
✅ TEST 2 PASSED - Min notice enforced
✅ TEST 3 PASSED - Response structure valid
```

---

## 📊 Diagnostic Summary

**Systems Status:**

- ✅ n8n container: Running (7+ hours uptime)
- ✅ Database: Connected (3 professionals active)
- ✅ Webhook endpoint: Accessible (responds with 404)
- ⚠️ Workflow status: Needs manual activation

**Next Steps:**

1. Activate WF 03 in n8n UI
2. Re-run tests: `./scripts/run_wf03_tests.sh`
3. Verify all 3 tests pass

---

## 🔮 Alternative: Production Webhook Path

If test mode continues to be an issue, update the workflow to use a production webhook path:

**Change in `03_Availability_Engine.json`:**

```json
{
  "parameters": {
    "httpMethod": "POST",
    "path": "availability-prod",  // Changed from "availability"
    "responseMode": "lastNode"
  },
  "webhookId": "availability-prod"  // Changed from "availability-direct"
}
```

Then update test script:

```bash
export N8N_WEBHOOK_URL="http://localhost:5678/webhook/availability-prod"
```

---

## 📝 Notes

- **Test Mode:** Webhooks only work for ONE call after clicking "Execute Workflow"
- **Production Mode:** Webhooks are always active and can handle unlimited calls
- **Workflow ID:** `c7Xlz-N2aAA2YENP5nGQg` (from GEMINI.md)

---

**Created:** 2026-01-13  
**Status:** Ready for user action
