import requests
import json
from datetime import datetime, timedelta
import pytz

# CONFIGURATION
WEBHOOK_URL = "http://localhost:5678/webhook-test/availability"  # Adjust if using production URL
PROFESSIONAL_ID = "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4" # Dr. Roger
TELEGRAM_ID = 5391760292

def get_tomorrow_dates():
    tz = pytz.timezone('America/Santiago')
    now = datetime.now(tz)
    tomorrow = now + timedelta(days=1)
    return tomorrow.strftime('%Y-%m-%d')

def test_availability():
    target_date = get_tomorrow_dates()
    print(f"🔍 Testing availability for: {target_date}")
    
    payload = {
        "professional_id": PROFESSIONAL_ID,
        "telegram_id": TELEGRAM_ID,
        "start_date": target_date,
        "end_date": target_date
    }
    
    try:
        response = requests.post(WEBHOOK_URL, json=payload)
        response.raise_for_status()
        data = response.json()
        
        if 'slots' in data:
            print(f"✅ Success! Found {len(data['slots'])} slots.")
            print("--- First 3 Slots ---")
            for slot in data['slots'][:3]:
                print(f"🕒 {slot['time']} ({slot['status']})")
            
            # Check GCal Sync Status
            if 'metadata' in data:
                print(f"📡 Sync Status: {data.get('sync_status', 'Unknown')}")
        else:
            print("❌ No slots returned (or error structure).")
            print(json.dumps(data, indent=2))
            
    except requests.exceptions.HTTPError as e:
        print(f"❌ HTTP Error: {e}")
        try:
            print(json.dumps(e.response.json(), indent=2))
        except:
            print(e.response.text)
    except Exception as e:
        print(f"❌ Error connecting to webhook: {e}")

if __name__ == "__main__":
    test_availability()
