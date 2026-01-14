
import unittest
from datetime import datetime, timedelta
try:
    from zoneinfo import ZoneInfo
except ImportError:
    # Fallback for older python versions if needed, but 3.13 has it
    from backports.zoneinfo import ZoneInfo

# Mock Data
MOCK_TIMEZONE = "America/Santiago"
NOW = datetime.now(ZoneInfo(MOCK_TIMEZONE))
MIN_NOTICE_HOURS = 2

# Helper to parse time
def parse_time(t_str, date_str):
    return datetime.strptime(f"{date_str} {t_str}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=ZoneInfo(MOCK_TIMEZONE))

class TestAvailabilityEngine(unittest.TestCase):
    def setUp(self):
        # Base Schedule: Mon (1) 09:00 - 12:00
        self.schedules = [{
            "day_of_week": 1, # Monday
            "start_time": "09:00:00",
            "end_time": "12:00:00",
            "slot_duration_minutes": 60,
            "timezone": MOCK_TIMEZONE
        }]
        
        # Calculate next Monday (Python: Monday is 0)
        days_ahead = 0 - NOW.weekday()
        if days_ahead <= 0: # Target day already happened this week
            days_ahead += 7
        self.next_monday = NOW + timedelta(days=days_ahead)
             
        self.monday_str = self.next_monday.strftime("%Y-%m-%d")

    def test_slot_generation(self):
        """Test basic slot generation without conflicts"""
        busy = []
        slots = self.calculate_slots(self.schedules, busy, self.monday_str)
        
        # Should have 09-10, 10-11, 11-12
        self.assertEqual(len(slots), 3)
        self.assertEqual(slots[0]['time'], "09:00")

    def test_collision_detection(self):
        """Test that a busy slot blocks availability"""
        # Busy from 10:00 to 11:00
        busy_start = parse_time("10:00:00", self.monday_str)
        busy_end = parse_time("11:00:00", self.monday_str)
        
        busy = [{
            "start": busy_start.timestamp() * 1000,
            "end": busy_end.timestamp() * 1000
        }]
        
        slots = self.calculate_slots(self.schedules, busy, self.monday_str)
        
        # Should have 09-10 and 11-12. 10-11 is blocked.
        self.assertEqual(len(slots), 2)
        times = [s['time'] for s in slots]
        self.assertIn("09:00", times)
        self.assertIn("11:00", times)
        self.assertNotIn("10:00", times)

    def test_min_notice(self):
        """Test that slots within min notice are blocked"""
        # Hack: Set NOW to be 08:30 on the target Monday
        # So 09:00 is within 2 hours (should be blocked)
        # 11:00 is > 2 hours (should be open)
        
        target_time = parse_time("08:30:00", self.monday_str)
        earliest_allowed = target_time + timedelta(hours=MIN_NOTICE_HOURS) # 10:30
        
        slots = self.calculate_slots(self.schedules, [], self.monday_str, now_override=target_time)
        
        # 09:00 start < 10:30 -> Blocked
        # 10:00 start < 10:30 -> Blocked
        # 11:00 start > 10:30 -> Open
        
        # Wait, logic is: slotStart > earliestAllowed? 
        # Code says: if (slotStart.isAfter(earliestAllowed))
        # 10:00 is NOT after 10:30.
        # 11:00 IS after 10:30.
        
        times = [s['time'] for s in slots]
        self.assertNotIn("09:00", times)
        self.assertNotIn("10:00", times)
        self.assertIn("11:00", times)

    def calculate_slots(self, schedules, busy_intervals, date_str, now_override=None):
        # Mini-implementation of the Node logic in Python
        tz = ZoneInfo(MOCK_TIMEZONE)
        now = now_override if now_override else datetime.now(tz)
        earliest_allowed = now + timedelta(hours=MIN_NOTICE_HOURS)
        
        slots = []
        
        # Parse date
        current_date = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=tz)
        day_of_week = current_date.weekday() # Mon=0, Sun=6 in Python... wait.
        # Postgres/JS: Sun=0, Mon=1. Python: Mon=0, Sun=6.
        # My Setup uses 1 for Monday.
        # Need to map python weekday to JS/Postgres style for this test
        # Python: 0=Mon, 1=Tue... 6=Sun
        # JS: 0=Sun, 1=Mon... 6=Sat
        
        # JS style day of week: Sun=0, Mon=1, ..., Sat=6
        js_day_of_week = (current_date.weekday() + 1) % 7
        
        # Filter for the correct day
        daily_rules = [s for s in schedules if s['day_of_week'] == js_day_of_week]
        print(f"DEBUG: Date {date_str}, DOW {current_date.weekday()}, JS_DOW {js_day_of_week}, Rules count: {len(daily_rules)}")
        
        
        for rule in daily_rules:
            # Parse times
            start_t = datetime.strptime(f"{date_str} {rule['start_time']}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz)
            end_t = datetime.strptime(f"{date_str} {rule['end_time']}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz)
            duration = rule['slot_duration_minutes']
            
            slot_start = start_t
            while slot_start + timedelta(minutes=duration) <= end_t:
                slot_end = slot_start + timedelta(minutes=duration)
                
                print(f"  DEBUG: Checking slot {slot_start.strftime('%H:%M')} vs earliest {earliest_allowed.strftime('%H:%M')}")
                if slot_start > earliest_allowed:
                    # Collision check
                    s_time = slot_start.timestamp() * 1000
                    e_time = slot_end.timestamp() * 1000
                    
                    is_busy = False
                    for b in busy_intervals:
                        # (BusyStart < SlotEnd) && (BusyEnd > SlotStart)
                        if b['start'] < e_time and b['end'] > s_time:
                            is_busy = True
                            break
                    
                    if not is_busy:
                        slots.append({
                            "time": slot_start.strftime("%H:%M"),
                            "start": slot_start.isoformat(),
                            "end": slot_end.isoformat()
                        })
                
                slot_start += timedelta(minutes=duration)
                
        return slots

if __name__ == '__main__':
    unittest.main()
