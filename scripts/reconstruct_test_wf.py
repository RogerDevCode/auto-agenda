import json

FILE_PATH = "workflows/03_Availability_Engine.json"

try:
    with open(FILE_PATH, 'r') as f:
        data = json.load(f)

    # 1. Clear all nodes and connections for a clean test version
    # We will only keep the Webhook and the Code node for now to see the data
    
    test_webhook = {
      "parameters": {
        "httpMethod": "POST",
        "path": "availability",
        "responseMode": "lastNode",
        "responseData": "allItemData"
      },
      "name": "Webhook: Test",
      "type": "n8n-nodes-base.webhook",
      "typeVersion": 1,
      "position": [100, 100],
      "webhookId": "test-availability-webhook"
    }

    test_code = {
      "parameters": {
        "jsCode": "return [{ json: { status: 'DEBUG', raw: $input.all()[0].json } }];"
      },
      "name": "Code: Debug",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [300, 100]
    }

    data['nodes'] = [test_webhook, test_code]
    data['connections'] = {
        "Webhook: Test": {
            "main": [[{"node": "Code: Debug", "type": "main", "index": 0}]]
        }
    }

    with open(FILE_PATH, 'w') as f_out:
        json.dump(data, f_out, indent=2)
    print("✅ Workflow reconstructed for clean DEBUG test.")

except Exception as e:
    print(f"❌ Error: {e}")
