import json

workflow = {
  "name": "02_Security_Firewall",
  "nodes": [
    {
      "parameters": {},
      "name": "Execute Workflow Trigger",
      "type": "n8n-nodes-base.executeWorkflowTrigger",
      "typeVersion": 1,
      "position": [200, 300]
    },
    {
      "parameters": {
        "operation": "executeQuery",
        "query": "INSERT INTO request_logs (telegram_id, endpoint, user_agent) VALUES ($1::bigint, 'telegram_gateway', 'telegram_bot') RETURNING id;",
        "additionalFields": {
          "queryParams": "={{ $json.telegram_id }}"
        }
      },
      "name": "Log Request",
      "type": "n8n-nodes-base.postgres",
      "typeVersion": 1,
      "position": [400, 300],
      "credentials": {
        "postgres": {
          "id": "AutoAgenda Postgres"
        }
      }
    },
    {
      "parameters": {
        "operation": "executeQuery",
        "query": "SELECT 
    check_rate_limit($1::bigint, 1, 15) as is_rate_limited, 
    COALESCE(u.is_blocked, false) as is_blocked, 
    COALESCE(u.active_strikes, 0) as active_strikes 
FROM (SELECT $1::bigint as tid) AS input 
LEFT JOIN users u ON u.telegram_id = input.tid;",
        "additionalFields": {
          "queryParams": "={{ $json.telegram_id }}"
        }
      },
      "name": "Postgres: Check User & Rate Limit",
      "type": "n8n-nodes-base.postgres",
      "typeVersion": 1,
      "position": [600, 300],
      "credentials": {
        "postgres": {
          "id": "AutoAgenda Postgres"
        }
      }
    },
    {
      "parameters": {
        "jsCode": "// RUT Validation Logic (Chilean National ID) - Module 11\nfunction cleanRut(rut) {\n  return typeof rut === 'string' ? rut.replace(/[^0-9kK]/g, '') : '';\n}\n
function validateRut(rut) {\n  if (!rut) return { isValid: true, clean: null, attempted: false }; 

  const clean = cleanRut(rut);
  if (clean.length < 2) return { isValid: false, clean: clean, attempted: true };

  const body = clean.slice(0, -1);
  let dv = clean.slice(-1).toUpperCase();

  let sum = 0;
  let multiplier = 2;
  for (let i = body.length - 1; i >= 0; i--) {
    sum += parseInt(body.charAt(i)) * multiplier;
    multiplier = multiplier === 7 ? 2 : multiplier + 1;
  }

  const expectedDvResult = 11 - (sum % 11);
  let expectedDv = expectedDvResult === 11 ? '0' : expectedDvResult === 10 ? 'K' : expectedDvResult.toString();

  return {
    isValid: dv === expectedDv,
    clean,
    attempted: true
  };
}

// SAFETY: Retrieve text_content directly from the Input Item
const currentItem = $input.item || { json: {} };
let text = currentItem.json.text_content || '';

let inputRut = null;
const rutRegex = /(\\d{1,3}(?:\\.\\d{3}){2}-[\\dkK]|\\d{7,8}-[\\dkK])/;
const match = text.match(rutRegex);
if (match) inputRut = match[0];

const validation = validateRut(inputRut);

return [{
  json: {
    ...currentItem.json,
    rut_validation: validation
  }
}];"
      },
      "name": "Code: Validate RUT",
      "type": "n8n-nodes-base.code",
      "typeVersion": 1,
      "position": [800, 300]
    },
    {
      "parameters": {
        "conditions": {
          "boolean": [
            {
              "value1": "={{ $json.is_blocked }}",
              "value2": true
            },
            {
              "value1": "={{ $json.is_rate_limited }}",
              "value2": true
            },
            {
              "value1": "={{ $json.rut_validation.attempted && !$json.rut_validation.isValid }}",
              "value2": true
            }
          ]
        },
        "combineOperation": "any"
      },
      "name": "If: Violation Found?",
      "type": "n8n-nodes-base.if",
      "typeVersion": 1,
      "position": [1050, 300]
    },
    {
      "parameters": {
        "operation": "executeQuery",
        "query": "INSERT INTO users (telegram_id, active_strikes, is_blocked, block_reason) 
VALUES ($1::bigint, 1, false, $2::text)
ON CONFLICT (telegram_id) 
DO UPDATE SET 
    active_strikes = users.active_strikes + 1,
    is_blocked = CASE WHEN users.active_strikes + 1 >= 3 THEN true ELSE users.is_blocked END,
    block_reason = CASE WHEN users.active_strikes + 1 >= 3 THEN 'REPEATED_VIOLATIONS' ELSE users.block_reason END
RETURNING active_strikes, is_blocked;",
        "additionalFields": {
          "queryParams": "={{ $json.telegram_id }}, {{ $node['Postgres: Check User & Rate Limit'].json.is_rate_limited ? 'RATE_LIMIT' : 'INVALID_RUT' }}"
        }
      },
      "name": "Postgres: Escalate Strike",
      "type": "n8n-nodes-base.postgres",
      "typeVersion": 1,
      "position": [1250, 450],
      "credentials": {
        "postgres": {
          "id": "AutoAgenda Postgres"
        }
      }
    },
    {
      "parameters": {
        "values": {
          "string": [
            {
              "name": "security_status",
              "value": "REJECTED"
            },
            {
              "name": "reason",
              "value": "={{ $node['Postgres: Check User & Rate Limit'].json.is_rate_limited ? 'RATE_LIMIT_EXCEEDED' : ($node['Postgres: Check User & Rate Limit'].json.is_blocked ? 'USER_BLOCKED' : 'INVALID_RUT') }}"
            }
          ]
        }
      },
      "name": "Set: Security Failure",
      "type": "n8n-nodes-base.set",
      "typeVersion": 1,
      "position": [1450, 450]
    },
    {
      "parameters": {
        "values": {
          "string": [
            {
              "name": "security_status",
              "value": "PASSED"
            }
          ]
        }
      },
      "name": "Set: Security Success",
      "type": "n8n-nodes-base.set",
      "typeVersion": 1,
      "position": [1450, 150]
    },
    {
      "parameters": {},
      "name": "Error Trigger",
      "type": "n8n-nodes-base.errorTrigger",
      "typeVersion": 1,
      "position": [800, 600]
    },
    {
      "parameters": {
        "values": {
          "string": [
            {
              "name": "security_status",
              "value": "ERROR"
            },
            {
              "name": "reason",
              "value": "INTERNAL_SYSTEM_ERROR"
            },
            {
              "name": "error_details",
              "value": "={{ $execution.error.message }}"
            }
          ]
        }
      },
      "name": "Set: System Error",
      "type": "n8n-nodes-base.set",
      "typeVersion": 1,
      "position": [1000, 600]
    }
  ],
  "connections": {
    "Execute Workflow Trigger": {
      "main": [
        [
          {
            "node": "Log Request",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Log Request": {
      "main": [
        [
          {
            "node": "Postgres: Check User & Rate Limit",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Postgres: Check User & Rate Limit": {
      "main": [
        [
          {
            "node": "Code: Validate RUT",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Code: Validate RUT": {
      "main": [
        [
          {
            "node": "If: Violation Found?",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "If: Violation Found?": {
      "main": [
        [
          {
            "node": "Postgres: Escalate Strike",
            "type": "main",
            "index": 0
          }
        ],
        [
          {
            "node": "Set: Security Success",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Postgres: Escalate Strike": {
      "main": [
        [
          {
            "node": "Set: Security Failure",
            "type": "main",
            "index": 0
          }
        ]
      ]
    },
    "Error Trigger": {
      "main": [
        [
          {
            "node": "Set: System Error",
            "type": "main",
            "index": 0
          }
        ]
      ]
    }
  }
}

with open('workflows/02_Security_Firewall.json', 'w') as f:
    json.dump(workflow, f, indent=2)

print("Successfully generated workflows/02_Security_Firewall.json")
