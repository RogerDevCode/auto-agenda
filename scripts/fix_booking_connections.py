import json

FILE_PATH = "workflows/04_Booking_Transaction.json"

try:
    with open(FILE_PATH, 'r') as f:
        data = json.load(f)

    # Replace old node name with new one in connections
    old_name = "Google Calendar: Create Event"
    new_name = "GCal HTTP: Create"
    
    connections_str = json.dumps(data['connections'])
    if old_name in connections_str:
        new_connections_str = connections_str.replace(old_name, new_name)
        data['connections'] = json.loads(new_connections_str)
        print(f"✅ Updated connections: {old_name} -> {new_name}")
    else:
        print("ℹ️ Connections already up to date or node name mismatch.")

    with open(FILE_PATH, 'w') as f:
        json.dump(data, f, indent=2)

except Exception as e:
    print(f"❌ Error: {e}")
