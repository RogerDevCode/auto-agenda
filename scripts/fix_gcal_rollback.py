#!/usr/bin/env python3
"""
Script to add GCal rollback logic to 04_Booking_Transaction.json
Fixes: CRITICAL-07 (Compensating transaction for GCal failures)
"""

import json
import sys

def add_gcal_rollback(filepath):
    """Add rollback logic for Google Calendar sync failures"""
    
    with open(filepath, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # New nodes for rollback logic
    check_gcal_error = {
        "parameters": {
            "conditions": {
                "options": {
                    "version": 2
                },
                "conditions": [{
                    "id": "gcal_failed",
                    "leftValue": "={{ $json.error }}",
                    "rightValue": "",
                    "operator": {
                        "type": "string",
                        "operation": "exists"
                    }
                }],
                "combinator": "and"
            }
        },
        "id": "check_gcal_error",
        "name": "If: GCal Failed?",
        "type": "n8n-nodes-base.if",
        "typeVersion": 2,
        "position": [2460, 320]
    }
    
    rollback_booking = {
        "parameters": {
            "operation": "executeQuery",
            "query": "DELETE FROM appointments WHERE id = $1::uuid RETURNING id;",
            "options": {
                "queryReplacement": "={{ [$('Postgres: Create Booking').first().json.id] }}"
            }
        },
        "id": "rollback_booking",
        "name": "Postgres: Rollback Booking",
        "type": "n8n-nodes-base.postgres",
        "typeVersion": 2.5,
        "position": [2680, 220],
        "credentials": {
            "postgres": {
                "id": "qH1L0vQH5JsbGTeR",
                "name": "AutoAgenda Postgres"
            }
        }
    }
    
    return_gcal_error = {
        "parameters": {
            "assignments": {
                "assignments": [
                    {
                        "id": "status_field",
                        "name": "status",
                        "value": "FAILED",
                        "type": "string"
                    },
                    {
                        "id": "error_field",
                        "name": "error",
                        "value": "CALENDAR_SYNC_ERROR",
                        "type": "string"
                    },
                    {
                        "id": "message_field",
                        "name": "message",
                        "value": "No se pudo sincronizar con Google Calendar. Intenta nuevamente.",
                        "type": "string"
                    }
                ]
            }
        },
        "id": "return_gcal_error",
        "name": "Return: GCal Sync Error",
        "type": "n8n-nodes-base.set",
        "typeVersion": 3.4,
        "position": [2900, 220]
    }
    
    # Add nodes
    workflow['nodes'].extend([check_gcal_error, rollback_booking, return_gcal_error])
    print("✅ Added 3 new nodes: If GCal Failed?, Rollback Booking, Return GCal Error")
    
    # Update connections
    # Google Calendar: Create Event → If: GCal Failed?
    for node_name, connections in workflow['connections'].items():
        if node_name == 'Google Calendar: Create Event':
            # Replace direct connection to Merge with connection to check
            workflow['connections'][node_name] = {
                "main": [[{
                    "node": "If: GCal Failed?",
                    "type": "main",
                    "index": 0
                }]]
            }
            print("✅ Updated Google Calendar → If GCal Failed? connection")
            break
    
    # Add new connections
    workflow['connections']['If: GCal Failed?'] = {
        "main": [
            [{
                "node": "Postgres: Rollback Booking",
                "type": "main",
                "index": 0
            }],
            [{
                "node": "Merge: Finalize",
                "type": "main",
                "index": 0
            }]
        ]
    }
    
    workflow['connections']['Postgres: Rollback Booking'] = {
        "main": [[{
            "node": "Return: GCal Sync Error",
            "type": "main",
            "index": 0
        }]]
    }
    
    print("✅ Added rollback flow connections")
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Successfully updated {filepath}")
    print("\n📋 ROLLBACK FLOW:")
    print("1. GCal Create Event fails → If: GCal Failed? (TRUE)")
    print("2. DELETE appointment from Postgres")
    print("3. Return error to user: 'CALENDAR_SYNC_ERROR'")
    print("4. If GCal succeeds → Continue to Merge: Finalize")
    return True

if __name__ == '__main__':
    filepath = '/home/manager/Sync/N8N Projects/AutoAgenda/workflows/04_Booking_Transaction.json'
    try:
        add_gcal_rollback(filepath)
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
