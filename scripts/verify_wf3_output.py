import json
import datetime
from zoneinfo import ZoneInfo

# Configuration
PROFESSIONAL_ID = "b2c12345-1111-2222-3333-444455556666"
TIMEZONE = "America/Santiago"

def get_verification_payload():
    """Generates the exact JSON payload to paste into n8n 'Execute Workflow'"""
    tz = ZoneInfo(TIMEZONE)
    now = datetime.datetime.now(tz)
    
    # Calculate next Monday to ensure we hit a work day
    days_ahead = 0 - now.weekday()
    if days_ahead <= 0: 
        days_ahead += 7
    next_monday = now + datetime.timedelta(days=days_ahead)
    
    start_date = next_monday.strftime("%Y-%m-%d")
    end_date = (next_monday + datetime.timedelta(days=1)).strftime("%Y-%m-%d")

    payload = {
        "professional_id": PROFESSIONAL_ID,
        "start_date": start_date,
        "end_date": end_date
    }
    
    print("\n--- 📋 STEP 1: COPY THIS INTO N8N ---")
    print(json.dumps(payload, indent=2))
    print("\n-------------------------------------")
    
    print(f"\n--- 🧪 EXPECTED BEHAVIOR ---")
    print(f"Target Date: {start_date} (Monday)")
    print(f"Professional: Dr. Test AutoAgenda ({PROFESSIONAL_ID})")
    print("Logic: Standard Schedule is 09:00-13:00 and 15:00-18:00")
    print("Expected Slots (approx):")
    print("  - 09:00, 09:30, 10:00, 10:30, 11:00, 11:30, 12:00, 12:30")
    print("  - 15:00, 15:30, 16:00, 16:30, 17:00, 17:30")
    print("\nIf you see these times in the n8n Output, the engine is PERFECT.")

if __name__ == "__main__":
    get_verification_payload()
