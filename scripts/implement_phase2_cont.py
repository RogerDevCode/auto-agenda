#!/usr/bin/env python3
"""
Phase 2 Continuation - Remaining High Priority Fixes
Implements: HIGH-05, HIGH-09, HIGH-11
"""

import json
import sys

def add_rate_limiting_to_availability(workflow_path):
    """Add rate limiting check before availability calculation"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # Add Execute Workflow node to call Firewall
    rate_limit_node = {
        "parameters": {
            "source": "database",
            "workflowId": "SJmdilLwF2IV7X9l",  # Firewall workflow ID
            "workflowInputs": {
                "mappingMode": "defineBelow",
                "value": {
                    "telegram_id": "={{ $json.telegram_id }}",
                    "text_content": ""
                }
            }
        },
        "id": "rate_limit_check",
        "name": "Exec: Rate Limit Check",
        "type": "n8n-nodes-base.executeWorkflow",
        "typeVersion": 1.1,
        "position": [4928, 496]
    }
    
    # Add If node to check rate limit result
    check_rate_limit = {
        "parameters": {
            "conditions": {
                "options": {
                    "version": 2
                },
                "conditions": [{
                    "id": "rate_ok",
                    "leftValue": "={{ $json.security_status }}",
                    "rightValue": "PASSED",
                    "operator": {
                        "type": "string",
                        "operation": "equals"
                    }
                }],
                "combinator": "and"
            }
        },
        "id": "check_rate_ok",
        "name": "If: Rate Limit OK?",
        "type": "n8n-nodes-base.if",
        "typeVersion": 2,
        "position": [5120, 496]
    }
    
    workflow['nodes'].extend([rate_limit_node, check_rate_limit])
    print("✅ Added rate limiting nodes to Availability Engine")
    print("⚠️  NOTE: Connections need to be manually adjusted in n8n UI")
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

def add_booking_success_logging(workflow_path):
    """Add event logging for successful bookings"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # Add logging node after successful booking
    log_success = {
        "parameters": {
            "operation": "executeQuery",
            "query": "INSERT INTO event_logs (event_type, professional_id, user_id, metadata, created_at) VALUES ('booking_created', $1::uuid, $2::uuid, jsonb_build_object('booking_id', $3::uuid, 'start_time', $4::text, 'end_time', $5::text), NOW());",
            "options": {
                "queryReplacement": "={{ [$('Code: Validate Input').first().json.professional_id, $('Code: Validate Input').first().json.user_id, $('Postgres: Create Booking').first().json.id, $('Postgres: Create Booking').first().json.start_time, $('Postgres: Create Booking').first().json.end_time] }}"
            }
        },
        "id": "log_booking_success",
        "name": "Postgres: Log Booking Success",
        "type": "n8n-nodes-base.postgres",
        "typeVersion": 2.5,
        "position": [2900, 420],
        "credentials": {
            "postgres": {
                "id": "qH1L0vQH5JsbGTeR",
                "name": "AutoAgenda Postgres"
            }
        },
        "continueOnFail": True
    }
    
    workflow['nodes'].append(log_success)
    print("✅ Added booking success logging node")
    print("⚠️  NOTE: Connect after 'Return: Success' node in n8n UI")
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

def add_gcal_retry_logic(workflow_path):
    """Add retry configuration to Google Calendar nodes"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    modified = False
    for node in workflow['nodes']:
        if node.get('type') == 'n8n-nodes-base.googleCalendar':
            # Add retry settings
            node['retryOnFail'] = True
            node['maxTries'] = 3
            node['waitBetweenTries'] = 1000  # 1 second
            print(f"✅ Added retry logic to '{node['name']}'")
            modified = True
    
    if modified:
        with open(workflow_path, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated {workflow_path}")
    return modified

if __name__ == '__main__':
    print("🚀 Continuing Phase 2 Implementation...\n")
    
    # HIGH-05: Add rate limiting to availability
    print("📌 HIGH-05: Adding rate limiting to Availability Engine")
    add_rate_limiting_to_availability('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json')
    print()
    
    # HIGH-09: Log successful bookings
    print("📌 HIGH-09: Adding booking success logging")
    add_booking_success_logging('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/04_Booking_Transaction.json')
    print()
    
    # HIGH-11: Add retry logic to GCal
    print("📌 HIGH-11: Adding retry logic to Google Calendar nodes")
    add_gcal_retry_logic('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json')
    add_gcal_retry_logic('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/04_Booking_Transaction.json')
    print()
    
    print("✅ Phase 2 (Continuation) Implementation Complete!")
    print("📋 Implemented: HIGH-05, HIGH-09, HIGH-11")
