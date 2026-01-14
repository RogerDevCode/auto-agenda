#!/usr/bin/env python3
"""
Script to add Error Trigger and Admin notification to 99_Keep_Alive.json
Fixes: CRITICAL-08 (Error handling)
"""

import json
import sys

def add_error_handling_to_keepalive(filepath):
    """Add Error Trigger and admin notification nodes"""
    
    with open(filepath, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # New nodes
    error_trigger = {
        "parameters": {},
        "name": "Error Trigger",
        "type": "n8n-nodes-base.errorTrigger",
        "typeVersion": 1,
        "position": [200, 500]
    }
    
    # Note: Admin Telegram ID should be configured
    alert_admin = {
        "parameters": {
            "chatId": "5391760292",  # Roger Gallegos (from memory)
            "text": "🚨 *Database Health Check Failed*\\n\\nPostgres connection error detected at {{ $now.toISO() }}",
            "additionalFields": {
                "parse_mode": "Markdown"
            }
        },
        "name": "Telegram: Alert Admin",
        "type": "n8n-nodes-base.telegram",
        "typeVersion": 1.2,
        "position": [400, 500],
        "credentials": {
            "telegramApi": {
                "id": "KGOR7voFnGIJfn1U",
                "name": "Telegram Bot AutoAgenda"
            }
        }
    }
    
    # Add nodes
    workflow['nodes'].extend([error_trigger, alert_admin])
    print("✅ Added 2 new nodes: Error Trigger, Alert Admin")
    
    # Add connection
    workflow['connections']['Error Trigger'] = {
        "main": [[{
            "node": "Telegram: Alert Admin",
            "type": "main",
            "index": 0
        }]]
    }
    print("✅ Added Error Trigger → Alert Admin connection")
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    
    print(f"\\n✅ Successfully updated {filepath}")
    return True

if __name__ == '__main__':
    filepath = '/home/manager/Sync/N8N Projects/AutoAgenda/workflows/99_Keep_Alive.json'
    try:
        add_error_handling_to_keepalive(filepath)
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
