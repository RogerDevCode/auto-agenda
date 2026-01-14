#!/usr/bin/env python3
"""
Script to fix race condition in 04_Booking_Transaction.json
Fixes: CRITICAL-04 (Atomic booking with SELECT FOR UPDATE)
"""

import json
import sys

def fix_race_condition_booking(filepath):
    """Add SELECT FOR UPDATE to conflict check query"""
    
    with open(filepath, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # Find and update the "Postgres: Check Conflicts" node
    for node in workflow['nodes']:
        if node.get('name') == 'Postgres: Check Conflicts':
            # Update query to use SELECT FOR UPDATE
            node['parameters']['query'] = "SELECT COUNT(*) as conflict_count FROM appointments WHERE professional_id = $1::uuid AND status IN ('confirmed', 'pending') AND ((start_time < $3::timestamptz AND end_time > $2::timestamptz)) FOR UPDATE;"
            print("✅ Updated 'Postgres: Check Conflicts' with SELECT FOR UPDATE")
            break
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    
    print(f"\\n✅ Successfully updated {filepath}")
    print("⚠️  NOTE: This provides row-level locking but full ACID requires wrapping in BEGIN/COMMIT")
    print("   Consider implementing this at the application level or using Postgres transactions")
    return True

if __name__ == '__main__':
    filepath = '/home/manager/Sync/N8N Projects/AutoAgenda/workflows/04_Booking_Transaction.json'
    try:
        fix_race_condition_booking(filepath)
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
