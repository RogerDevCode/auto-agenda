import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "89e6b5bf-ce90-4b99-a936-23feb534a773"

with open(FILE_PATH, 'r') as f:
    data = json.load(f)

for node in data['nodes']:
    if node['id'] == NODE_ID:
        code = node['parameters']['jsCode']
        
        target = "const validation = validateAgainstSchema(inputData, schema);"
        
        # We replace the validation call with a Forced Return
        replacement = """
const validation = validateAgainstSchema(inputData, schema);
return [{
    json: {
        status: 'DEBUG_FORCED',
        input_seen: inputData,
        raw_input: rawInput,
        validation_result: validation
    }
}];
"""
        if target in code:
            node['parameters']['jsCode'] = code.replace(target, replacement)
            with open(FILE_PATH, 'w') as f_out:
                json.dump(data, f_out, indent=2)
            print("✅ Forced Debug applied.")
        else:
            print("❌ Target for debug injection not found.")

