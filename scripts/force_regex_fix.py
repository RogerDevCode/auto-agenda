import json
import os

FILES = ["workflows/01_Telegram_Gateway.json", "workflows/04_Booking_Transaction.json"]
OLD_REGEX = "[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
NEW_REGEX = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"

for file_path in FILES:
    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            content = f.read()
        
        if OLD_REGEX in content:
            new_content = content.replace(OLD_REGEX, NEW_REGEX)
            with open(file_path, 'w') as f:
                f.write(new_content)
            print(f"✅ Patched {file_path}")
        else:
            print(f"ℹ️ Regex not found in {file_path} or already patched.")
