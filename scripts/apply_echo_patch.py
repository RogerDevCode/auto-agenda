import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "89e6b5bf-ce90-4b99-a936-23feb534a773"

with open(FILE_PATH, 'r') as f:
    data = json.load(f)

for node in data['nodes']:
    if node['id'] == NODE_ID:
        # Inject Debug at the VERY START
        debug_code = """
const rawInput = $input.all()[0].json || {};
return [{ json: { debug_raw: rawInput, body_check: rawInput.body } }];
"""
        node['parameters']['jsCode'] = debug_code
        break

with open(FILE_PATH, 'w') as f_out:
    json.dump(data, f_out, indent=2)
print("✅ Echo Patch applied.")
