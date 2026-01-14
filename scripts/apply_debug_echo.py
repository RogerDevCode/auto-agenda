import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "89e6b5bf-ce90-4b99-a936-23feb534a773"

with open(FILE_PATH, 'r') as f:
    data = json.load(f)

for node in data['nodes']:
    if node['id'] == NODE_ID:
        code = node['parameters']['jsCode']
        
        # Inject Debug Echo at the very end, overriding everything
        debug_code = """
// DEBUG: ECHO INPUT
return [{
    json: {
        status: 'DEBUG',
        input_seen: inputData,
        raw_input: rawInput,
        validation_valid: validation.valid,
        validation_errors: validation.errors
    }
}];
"""
        # Append to the end
        node['parameters']['jsCode'] = code + debug_code
        
        with open(FILE_PATH, 'w') as f_out:
            json.dump(data, f_out, indent=2)
        print("✅ Debug Echo applied.")
