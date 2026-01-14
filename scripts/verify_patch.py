import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "89e6b5bf-ce90-4b99-a936-23feb534a773"

with open(FILE_PATH, 'r') as f:
    data = json.load(f)

for node in data['nodes']:
    if node['id'] == NODE_ID:
        code = node['parameters']['jsCode']
        print("--- CURRENT CODE START ---")
        print(code[:500]) # Print first 500 chars
        print("--- CURRENT CODE END ---")
        
        target = "const inputData = $input.all()[0].json || {};"
        patch = "const rawInput = $input.all()[0].json || {};\nconst inputData = rawInput.body || rawInput;"
        
        if target in code:
            print("❌ Target found (Patch NOT applied). Applying now...")
            node['parameters']['jsCode'] = code.replace(target, patch)
            with open(FILE_PATH, 'w') as f_out:
                json.dump(data, f_out, indent=2)
            print("✅ Patch applied.")
        elif "const rawInput" in code:
            print("✅ Patch ALREADY applied.")
        else:
            print("⚠️ Target string mismatch. Cannot patch automatically.")
            # Search for what IS there
            start_idx = code.find("// AVAILABILITY REQUEST SCHEMA")
            if start_idx != -1:
                print("Context found:")
                print(code[start_idx:start_idx+200])
