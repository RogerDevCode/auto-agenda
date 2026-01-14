import json

FILE_PATH = "workflows/04_Booking_Transaction.json"

try:
    with open(FILE_PATH, 'r') as f:
        data = json.load(f)

    patched = False
    for node in data['nodes']:
        if node['name'] == "Return: Validation Error":
            assignments = node['parameters']['assignments']['assignments']
            for a in assignments:
                if a['id'] == 'details':
                    a['value'] = "={{ $json.details }}" # FIX THE TYPO
                    print("✅ Details field fixed.")
                    patched = True
                    break
    
    if patched:
        with open(FILE_PATH, 'w') as f:
            json.dump(data, f, indent=2)
    else:
        print("ℹ️ No fix needed or node not found.")

except Exception as e:
    print(f"❌ Error: {e}")
