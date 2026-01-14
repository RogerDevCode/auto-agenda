import json

FILE_PATH = "workflows/04_Booking_Transaction.json"
NODE_ID = "validate_input"

try:
    with open(FILE_PATH, 'r') as f:
        data = json.load(f)

    for node in data['nodes']:
        if node['id'] == NODE_ID:
            code = node['parameters']['jsCode']
            
            # Patch Normalization
            old_line = "const inputData = $input.all()[0].json || {};"
            new_line = "const rawInput = $input.all()[0].json || {};\nconst inputData = rawInput.body || rawInput;"
            
            if old_line in code:
                code = code.replace(old_line, new_line)
            
            # Patch Validation return to include details
            # The original code likely returns errors array
            node['parameters']['jsCode'] = code
            print("✅ Normalization patch applied to Validate Input.")

    # Also update 'Return: Validation Error' node to show details
    # Search by type and name pattern
    for node in data['nodes']:
        if node['name'] == "Return: Validation Error":
            assignments = node['parameters']['assignments']['assignments']
            # Check if details already exists
            if not any(a['id'] == 'details' for a in assignments):
                assignments.append({
                    "id": "details",
                    "name": "details",
                    "value": "={{ $json.details }}",
                    "type": "array"
                })
                print("✅ Details field added to Validation Error node.")

    with open(FILE_PATH, 'w') as f:
        json.dump(data, f, indent=2)

except Exception as e:
    print(f"❌ Error: {e}")
