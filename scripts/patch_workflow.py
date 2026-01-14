import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "89e6b5bf-ce90-4b99-a936-23feb534a773"

try:
    with open(FILE_PATH, 'r') as f:
        data = json.load(f)

    patched = False
    for node in data['nodes']:
        if node['id'] == NODE_ID:
            code = node['parameters']['jsCode']
            target = "const inputData = $input.all()[0].json || {};"
            replacement = "const rawInput = $input.all()[0].json || {};\nconst inputData = rawInput.body || rawInput;"
            
            if target in code:
                node['parameters']['jsCode'] = code.replace(target, replacement)
                patched = True
                print("✅ Patch applied successfully.")
            elif "const rawInput" in code:
                print("ℹ️ Patch already present.")
                patched = True # Already done
            else:
                print("❌ Target string not found in node code.")
                # print(code[-500:]) # Debug

    if patched:
        with open(FILE_PATH, 'w') as f:
            json.dump(data, f, indent=2)
    else:
        print("❌ Node not found or patch failed.")

except Exception as e:
    print(f"❌ Error: {e}")
