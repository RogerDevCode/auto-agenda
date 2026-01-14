#!/usr/bin/env python3
"""
Sprint 2 Implementation - Correlation IDs
Implements: MED-07 (Structured logging with correlation IDs)
"""

import json
import sys

def add_correlation_id_to_gateway(workflow_path):
    """Add correlation ID generation to Gateway workflow"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Normalize Input':
            current_code = node['parameters']['jsCode']
            
            # Add correlation ID generation at the beginning
            new_code = """const inputData = $input.all()[0].json;
const body = inputData.body || inputData;

// Generate correlation ID for request tracing
const correlationId = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
const requestTimestamp = new Date().toISOString();

""" + current_code.split('const body = inputData.body || inputData;')[1]
            
            # Add correlation_id to return statement
            new_code = new_code.replace(
                'return [{ json: {',
                'return [{ json: {\n        correlation_id: correlationId,\n        request_timestamp: requestTimestamp,'
            )
            
            node['parameters']['jsCode'] = new_code
            print("✅ Added correlation ID generation to 'Code: Normalize Input'")
            break
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

def update_execute_workflow_nodes(workflow_path):
    """Update Execute Workflow nodes to propagate correlation ID"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    modified = False
    for node in workflow['nodes']:
        if node.get('type') == 'n8n-nodes-base.executeWorkflow':
            # Add correlation_id to workflowInputs
            if 'workflowInputs' in node['parameters']:
                if 'value' in node['parameters']['workflowInputs']:
                    node['parameters']['workflowInputs']['value']['correlation_id'] = "={{ $json.correlation_id }}"
                    print(f"✅ Added correlation_id propagation to '{node['name']}'")
                    modified = True
    
    if modified:
        with open(workflow_path, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated {workflow_path}")
    return modified

if __name__ == '__main__':
    print("🚀 Sprint 2 - Correlation IDs Implementation\n")
    
    # Add correlation ID generation to Gateway
    print("📌 MED-07: Adding correlation ID to Gateway")
    add_correlation_id_to_gateway('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json')
    print()
    
    # Propagate through all Execute Workflow nodes
    print("📌 Propagating correlation IDs through workflows")
    update_execute_workflow_nodes('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json')
    print()
    
    print("✅ Correlation ID implementation complete!")
    print("\n📋 Next Steps:")
    print("1. Update all Postgres logging nodes to include correlation_id")
    print("2. Add correlation_id to error responses")
    print("3. Query logs: SELECT * FROM event_logs WHERE correlation_id = 'id' ORDER BY created_at;")
