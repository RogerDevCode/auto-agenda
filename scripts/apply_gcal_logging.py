import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "calc-slots-node"

with open(FILE_PATH, 'r') as f:
    data = json.load(f)

for node in data['nodes']:
    if node['id'] == NODE_ID:
        code = node['parameters']['jsCode']
        
        # Inject logging for GCal items
        log_code = """
const gcalItems = $('Google Calendar: Get Busy').all();
console.log('[DEBUG] GCal Items Found:', gcalItems.length);
if (gcalItems.length > 0) {
    console.log('[DEBUG] First GCal Item:', JSON.stringify(gcalItems[0].json));
}
"""
        # Find where to insert (after const gcalItems...)
        target = "const gcalItems = $('Google Calendar: Get Busy').all();"
        if target in code:
            node['parameters']['jsCode'] = code.replace(target, target + log_code)
            with open(FILE_PATH, 'w') as f_out:
                json.dump(data, f_out, indent=2)
            print("✅ GCal Logging applied.")
        else:
            print("❌ Target code not found.")

