import requests
import json
from datetime import datetime, timedelta
import pytz

# CONFIGURATION
WEBHOOK_URL = "http://localhost:5678/webhook-test/booking"
PROFESSIONAL_ID = "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4" # Dr. Roger
USER_ID = "a1111111-1111-1111-1111-111111111111" # Roger (User) seeded ID

def get_booking_time():
    # Booking for Tomorrow 15:00 - 15:30
    tz = pytz.timezone('America/Santiago')
    now = datetime.now(tz)
    tomorrow = now + timedelta(days=1)
    
    start = tomorrow.replace(hour=15, minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=30)
    
    return start.isoformat(), end.isoformat()

def test_booking():
    start_iso, end_iso = get_booking_time()
    print(f"🚀 Attempting to book: {start_iso} to {end_iso}")
    
    payload = {
        "professional_id": PROFESSIONAL_ID,
        "user_id": USER_ID,
        "service_id": "0833b301-4b02-44f4-92a4-f862575f5f6c", # General Service
        "start_time": start_iso,
        "end_time": end_iso,
        "event_title": "TEST BOOKING E2E"
    }
    
    try:
        response = requests.post(WEBHOOK_URL, json=payload)
        response.raise_for_status()
        data = response.json()
        
        print("\n📝 Response:")
        print(json.dumps(data, indent=2))
        
        if data.get('status') == 'SUCCESS':
            print("✅ Booking Successful!")
            print(f"🆔 Booking ID: {data.get('booking_id')}")
        else:
            print("❌ Booking Failed (Logic Error)")
            
    except Exception as e:
        print(f"❌ Error connecting to webhook: {e}")
        try:
            print(e.response.text)
        except:
            pass

if __name__ == "__main__":
    test_booking()
