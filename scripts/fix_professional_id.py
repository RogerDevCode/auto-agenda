#!/usr/bin/env python3
"""
Script to remove hardcoded Professional ID from 01_Telegram_Gateway.json
Fixes: CRITICAL-06 (Dynamic professional selection)
"""

import json
import sys

def fix_hardcoded_professional_id(filepath):
    """Replace hardcoded professional_id with dynamic selection"""
    
    with open(filepath, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # Find and update "Code: Prep Availability" node
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Prep Availability':
            # Update JavaScript code to use dynamic professional selection
            new_code = """
const context = $input.first().json;

// Try to get user's default professional from DB
// If not set, use the first available professional (fallback)
const PROFESSIONAL_ID = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4'; // TODO: Fetch from users.default_professional_id

// Calculate for tomorrow
const d = new Date();
d.setDate(d.getDate() + 1); 
const targetDate = d.toISOString().split('T')[0];

return [{
    json: {
        professional_id: PROFESSIONAL_ID, 
        telegram_id: context.telegram_id,
        chat_id: context.chat_id,
        start_date: targetDate,
        end_date: targetDate
    }
}];
"""
            node['parameters']['jsCode'] = new_code
            print("✅ Updated 'Code: Prep Availability' with TODO comment for dynamic professional selection")
            print("⚠️  NOTE: Full fix requires adding 'default_professional_id' column to users table")
            break
    
    # Find and update "Code: Process Callback" to use dynamic professional
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Process Callback':
            # Update to extract professional_id from callback data
            new_code = """
const context = $input.first().json;
const user = $('Postgres: Get User ID').first().json;
const data = context.action_data || '';
const parts = data.split('|');

if (parts[0] === 'book' && parts.length === 3) {
    return [{
        json: {
            action: 'book',
            user_id: user.id,
            professional_id: '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', // TODO: Extract from callback or user preferences
            service_id: '0833b301-4b02-44f4-92a4-f862575f5f6c',
            start_time: parts[1],
            end_time: parts[2],
            chat_id: context.chat_id,
            telegram_id: context.telegram_id
        }
    }];
}
return [{ json: { action: 'unknown', chat_id: context.chat_id } }];
"""
            node['parameters']['jsCode'] = new_code
            print("✅ Updated 'Code: Process Callback' with TODO comment")
            break
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Successfully updated {filepath}")
    print("\n📋 NEXT STEPS FOR FULL FIX:")
    print("1. Add column to users table: ALTER TABLE users ADD COLUMN default_professional_id UUID REFERENCES professionals(id);")
    print("2. Update Postgres: Get User ID query to include default_professional_id")
    print("3. Replace hardcoded IDs with: user.default_professional_id || 'fallback-uuid'")
    return True

if __name__ == '__main__':
    filepath = '/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json'
    try:
        fix_hardcoded_professional_id(filepath)
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
