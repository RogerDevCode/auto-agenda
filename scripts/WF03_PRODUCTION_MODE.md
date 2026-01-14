# WF 03 Production Mode - Quick Reference

## 🚀 Quick Fix (Do This Now)

### Step 1: Re-import Workflow

1. Open n8n: `http://localhost:5678`
2. Go to **Workflows** → Find `03_Availability_Engine`
3. Click **"..."** menu → **Delete workflow** (confirm)
4. Click **"Import from File"** (top right)
5. Select: `/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json`
6. Click **"Import"**
7. Toggle **"Active"** switch (should turn GREEN)

### Step 2: Run Tests

```bash
cd /home/manager/Sync/N8N\ Projects/AutoAgenda
source test_venv/bin/activate
python3 scripts/test_wf03_e2e_gcal.py
```

---

## 📊 What Changed

| Before (Test Mode) | After (Production Mode) |
|-------------------|------------------------|
| `/webhook-test/availability` | `/webhook/availability` |
| Single-use (1 call only) | Unlimited calls |
| Requires "Execute Workflow" click | Always active |
| `webhookId: "availability-direct"` | No `webhookId` |

---

## ✅ Expected Test Results

After re-import, you should see:

```
✅ TEST 1 PASSED - GCal conflict detection
✅ TEST 2 PASSED - Min notice enforced  
✅ TEST 3 PASSED - Response structure valid

Pass Rate: 100.0%
```

---

## 🔍 Troubleshooting

### If still getting 404

- Verify workflow is **Active** (green toggle)
- Check workflow name is exactly `03_Availability_Engine`
- Restart n8n: `docker restart n8n`

### If getting 500 error

- Check n8n execution logs in UI
- Verify database credentials in workflow
- Check Google Calendar credentials are valid

---

**Updated:** 2026-01-13 16:58  
**Status:** Ready for re-import
