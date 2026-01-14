#!/usr/bin/env python3
"""
Sprint 1 Implementation - Quick Wins
Implements: MED-01 (Merge optimization) and MED-05 (Soft delete)
"""

import json
import sys

def optimize_merge_node(workflow_path):
    """Change Merge node from chooseBranch to append mode"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    for node in workflow['nodes']:
        if node.get('name') == 'Merge: Sources':
            # Update to append mode
            node['parameters'] = {"mode": "append"}
            print("✅ Optimized 'Merge: Sources' node (chooseBranch → append)")
            
            with open(workflow_path, 'w', encoding='utf-8') as f:
                json.dump(workflow, f, indent=2, ensure_ascii=False)
            print(f"✅ Updated {workflow_path}")
            return True
    
    print("⚠️  'Merge: Sources' node not found")
    return False

if __name__ == '__main__':
    print("🚀 Sprint 1 Implementation - Quick Wins\n")
    
    # MED-01: Optimize Merge node
    print("📌 MED-01: Optimizing Merge node")
    optimize_merge_node('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json')
    print("\n✅ Sprint 1 (Part 1) Complete!")
    print("⏱️  Time: ~5 minutes")
    print("\n📋 Next: MED-05 (Soft delete) - Run database migration")
