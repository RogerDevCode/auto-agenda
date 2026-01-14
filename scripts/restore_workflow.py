import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "89e6b5bf-ce90-4b99-a936-23feb534a773"

try:
    with open(FILE_PATH, 'r') as f:
        data = json.load(f)

    # 1. Restore the original clean JS logic from our debug file
    with open('scripts/debug_avail_logic.js', 'r') as f_js:
        clean_code = f_js.read()
    
    # 2. Apply the rawInput fix to the clean code
    target = "const inputData = $input.all()[0].json || {};"
    patch = "const rawInput = $input.all()[0].json || {};\nconst inputData = rawInput.body || rawInput;"
    final_code = clean_code.replace(target, patch)

    # 3. Update the node
    for node in data['nodes']:
        if node['id'] == NODE_ID:
            node['parameters']['jsCode'] = final_code
            print("✅ Node JS code restored and patched.")
        
        # 4. Re-enable the trigger
        if node['type'] == "n8n-nodes-base.executeWorkflowTrigger":
            node.pop('disabled', None)
            print("✅ Trigger re-enabled.")

    with open(FILE_PATH, 'w') as f_out:
        json.dump(data, f_out, indent=2)
    print("✅ Workflow file fully restored and sanitized.")

except Exception as e:
    print(f"❌ Error during restoration: {e}")
