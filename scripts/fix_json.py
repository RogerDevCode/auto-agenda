import json
import os
import re
import sys

files = [
    'workflows/01_Telegram_Gateway.json',
    'workflows/02_Security_Firewall.json',
    'workflows/03_Availability_Engine.json',
    'workflows/04_Booking_Transaction.json'
]

for file_path in files:
    if not os.path.exists(file_path):
        print(f"⚠️ File not found: {file_path}")
        continue

    print(f"🔧 Processing {file_path}...")
    with open(file_path, 'r') as f:
        content = f.read()

    # Manual cleanup for common n8n export -> illegal JSON artifacts
    # 1. Remove trailing commas before closing braces/brackets
    content = re.sub(r',\s*([\]}])', r'\1', content)

    try:
        data = json.loads(content)
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"✅ {file_path} fixed and formatted.")
    except Exception as e:
        print(f"❌ Error fixing {file_path}: {e}")
        # Show context around the error
        match = re.search(r'char (\d+)', str(e))
        if match:
            pos = int(match.group(1))
            start = max(0, pos - 40)
            end = min(len(content), pos + 40)
            print(f"Context: ...{content[start:end]}...")