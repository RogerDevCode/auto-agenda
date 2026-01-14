#!/usr/bin/env python3
"""
n8n Workflow Import & Configuration Guide
Generates step-by-step instructions for importing AutoAgenda workflows
"""

import json
import os

def generate_import_guide():
    workflows = [
        ('02_Security_Firewall.json', '02_Security_Firewall'),
        ('03_Availability_Engine.json', '03_Availability_Engine'),
        ('04_Booking_Transaction.json', '04_Booking_Transaction'),
        ('01_Telegram_Gateway.json', '01_Telegram_Gateway')
    ]
    
    print("=" * 70)
    print("AutoAgenda n8n Import Guide")
    print("=" * 70)
    print()
    
    print("⚠️  CRITICAL: Import workflows in this EXACT order:")
    print()
    
    for idx, (filename, wf_name) in enumerate(workflows, 1):
        filepath = f'workflows/{filename}'
        if os.path.exists(filepath):
            with open(filepath) as f:
                data = json.load(f)
            node_count = len(data.get('nodes', []))
            print(f"{idx}. {wf_name}")
            print(f"   File: {filename}")
            print(f"   Nodes: {node_count}")
            print()
        else:
            print(f"{idx}. {wf_name} - FILE NOT FOUND")
            print()
    
    print("-" * 70)
    print("Import Steps:")
    print("-" * 70)
    print()
    print("1. Open n8n UI (http://localhost:5678)")
    print("2. Go to Workflows → Import from File")
    print("3. Import workflows 2, 3, 4 FIRST (in order)")
    print("4. Import workflow 1 LAST")
    print()
    print("⚠️  Why this order?")
    print("   WF01 references WF02, WF03, WF04 by name.")
    print("   n8n must find those workflows in the database first.")
    print()
    
    print("-" * 70)
    print("Post-Import Configuration:")
    print("-" * 70)
    print()
    print("1. Configure Telegram Bot Credentials:")
    print("   - Go to Settings → Credentials")
    print("   - Create new 'Telegram API' credential")
    print("   - Name: 'Telegram Bot AutoAgenda'")
    print("   - Add Bot Token from @BotFather")
    print()
    print("2. Configure Postgres Credentials:")
    print("   - Create new 'Postgres' credential")
    print("   - Name: 'AutoAgenda Postgres'")
    print("   - Add Supabase connection details")
    print()
    print("3. Configure Google Calendar Credentials:")
    print("   - Create new 'Google Calendar OAuth2 API' credential")
    print("   - Name: 'Google Calendar AutoAgenda'")
    print("   - Complete OAuth flow")
    print()
    
    print("-" * 70)
    print("Verification:")
    print("-" * 70)
    print()
    print("1. Open WF01 (Telegram Gateway)")
    print("2. Check Execute Workflow nodes:")
    print("   - Should show workflow names (no '?' icons)")
    print("   - Should auto-resolve to workflow IDs")
    print()
    print("3. Check Telegram nodes:")
    print("   - Should show green checkmark (credentials OK)")
    print("   - No red triangle warnings")
    print()
    print("4. Test execution:")
    print("   - Send test message to Telegram bot")
    print("   - Verify flow executes without errors")
    print()

if __name__ == '__main__':
    generate_import_guide()
