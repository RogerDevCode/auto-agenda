#!/usr/bin/env python3
"""
Script to safely add missing nodes to 01_Telegram_Gateway.json
Fixes: CRITICAL-01 (Error Trigger), CRITICAL-03 (Get User ID), HIGH-02 (chat_id fix)
"""

import json
import sys

def add_nodes_to_gateway(filepath):
    """Add Error Trigger, System Error, and Get User ID nodes"""
    
    with open(filepath, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # New nodes to add
    error_trigger = {
        "parameters": {},
        "id": "error_handler",
        "name": "Error Trigger",
        "type": "n8n-nodes-base.errorTrigger",
        "typeVersion": 1,
        "position": [660, 800]
    }
    
    error_notify = {
        "parameters": {
            "chatId": "={{ $('Code: Normalize Input').first().json.chat_id || '0' }}",
            "text": "⚠️ *Error del Sistema*\\n\\nOcurrió un problema temporal. Intenta nuevamente en unos minutos.",
            "additionalFields": {
                "parse_mode": "Markdown"
            }
        },
        "id": "error_notify",
        "name": "Telegram: System Error",
        "type": "n8n-nodes-base.telegram",
        "typeVersion": 1.2,
        "position": [880, 800],
        "credentials": {
            "telegramApi": {
                "id": "KGOR7voFnGIJfn1U",
                "name": "Telegram Bot AutoAgenda"
            }
        }
    }
    
    get_user = {
        "parameters": {
            "operation": "executeQuery",
            "query": "SELECT id, telegram_id, name FROM users WHERE telegram_id = $1::bigint;",
            "options": {
                "queryReplacement": "={{ [parseInt($json.telegram_id)] }}"
            }
        },
        "id": "get_user",
        "name": "Postgres: Get User ID",
        "type": "n8n-nodes-base.postgres",
        "typeVersion": 2.5,
        "position": [1760, 560],
        "credentials": {
            "postgres": {
                "id": "qH1L0vQH5JsbGTeR",
                "name": "AutoAgenda Postgres"
            }
        }
    }
    
    # Fix chat_id in Telegram: Blocked node
    for node in workflow['nodes']:
        if node.get('name') == 'Telegram: Blocked':
            node['parameters']['chatId'] = "={{ $json.chat_id }}"
            print("✅ Fixed chat_id in 'Telegram: Blocked'")
    
    # Add new nodes
    workflow['nodes'].extend([error_trigger, error_notify, get_user])
    print("✅ Added 3 new nodes: Error Trigger, System Error, Get User ID")
    
    # Add connections for error handling
    if 'Error Trigger' not in workflow['connections']:
        workflow['connections']['Error Trigger'] = {
            "main": [[{
                "node": "Telegram: System Error",
                "type": "main",
                "index": 0
            }]]
        }
        print("✅ Added Error Trigger → System Error connection")
    
    # Add connection: Code: Process Callback → Postgres: Get User ID
    if 'Code: Process Callback' in workflow['connections']:
        workflow['connections']['Code: Process Callback']['main'][0].insert(0, {
            "node": "Postgres: Get User ID",
            "type": "main",
            "index": 0
        })
        print("✅ Added Process Callback → Get User ID connection")
    
    # Add connection: Postgres: Get User ID → If: Action is Book?
    workflow['connections']['Postgres: Get User ID'] = {
        "main": [[{
            "node": "If: Action is Book?",
            "type": "main",
            "index": 0
        }]]
    }
    print("✅ Added Get User ID → Action is Book? connection")
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    
    print(f"\\n✅ Successfully updated {filepath}")
    return True

if __name__ == '__main__':
    filepath = '/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json'
    try:
        add_nodes_to_gateway(filepath)
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
