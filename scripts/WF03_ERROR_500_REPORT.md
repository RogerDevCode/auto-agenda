# WF 03 Error 500 - Diagnostic Report

## 🔴 Current Status

**All tests failing with HTTP 500 error**

```
Response: {"message":"Error in workflow"}
Status: 500 Internal Server Error
Attempts: 9/9 failed (3 tests × 3 retries each)
```

---

## 📊 Test Execution Summary

| Test | Attempts | Result | Error |
|------|----------|--------|-------|
| GCal Conflict Detection | 3/3 | FAILED | 500 Error |
| Min Notice Enforcement | 3/3 | FAILED | 500 Error |
| Response Structure | 3/3 | FAILED | 500 Error |

**Pass Rate:** 0%  
**Duration:** 36.81s

---

## 🔍 Root Cause Analysis

### What We Know

✅ **n8n is accessible** - Server responds to requests  
✅ **Webhook is registered** - No 404 errors  
✅ **Workflow is active** - Receiving and processing requests  
❌ **Workflow execution fails** - Error during processing

### Possible Causes

1. **Database Connection Issue**
   - Postgres credentials incorrect in workflow
   - RLS policies blocking query
   - Missing `professional_id` in database

2. **Google Calendar API Issue**
   - OAuth token expired
   - Calendar ID mismatch
   - API quota exceeded

3. **Code Node Error**
   - JavaScript syntax error
   - Missing `luxon` library
   - Null reference exception

4. **Data Format Issue**
   - `professional_id` UUID format mismatch
   - Date format incompatibility
   - Missing required fields

---

## 🔧 Required Actions

### Step 1: Check n8n Execution Logs

1. Open `https://n8n.stax.ink/workflow/c7Xlz-N2aAA2YENP5nGQg`
2. Click **"Executions"** tab (left sidebar)
3. Find the most recent failed execution
4. Click to view details
5. **Look for the red error node** - this shows where it failed
6. **Copy the error message**

### Step 2: Common Fixes

#### If error is "professional not found"

```sql
-- Verify professional exists in database
SELECT id, name, google_calendar_id 
FROM professionals 
WHERE id = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4';
```

#### If error is "Google Calendar authentication failed"

- Go to n8n **Credentials** → **Google Calendar account**
- Click **"Reconnect"** to refresh OAuth token

#### If error is "Luxon is not defined"

- Check **Code: Calculate Slots** node
- Verify `const { DateTime } = require('luxon');` is present

---

## 🧪 Manual Test (Bypass Automated Tests)

Test the workflow directly via n8n UI:

1. Open workflow in n8n
2. Click **"Execute Workflow"** button
3. In the **Webhook node**, click **"Listen for Test Event"**
4. Send test request:

```bash
curl -X POST https://n8n.stax.ink/webhook/availability \
  -H "Content-Type: application/json" \
  -d '{
    "professional_id": "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4",
    "start_date": "2026-01-14",
    "end_date": "2026-01-14"
  }'
```

1. **Watch which node turns red** - that's the failing node
2. Click the red node to see the error details

---

## 📋 Information Needed

Please provide:

1. **Error message** from n8n execution logs
2. **Which node failed** (name of the red node)
3. **Error details** (full stack trace if available)

With this information, I can create a targeted fix.

---

## 🔮 Next Steps

Once we identify the specific error:

1. Fix the workflow configuration
2. Re-run automated tests
3. Verify 100% pass rate
4. Document the fix in walkthrough

---

**Created:** 2026-01-13 16:58  
**Status:** Awaiting n8n execution logs  
**Priority:** HIGH - Blocking test suite validation
