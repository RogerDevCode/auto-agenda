import json

# Define queries as simple Python strings first to avoid nesting hell
log_query = '={{ "INSERT INTO request_logs (telegram_id, endpoint, user_agent) VALUES (" + $json.telegram_id + "::bigint, \'telegram_gateway\', \'telegram_bot\') RETURNING id;" }}'

check_query = '={{ "SELECT check_rate_limit(" + $json.telegram_id + "::bigint, 1, 15) as is_rate_limited, COALESCE(u.is_blocked, false) as is_blocked, COALESCE(u.active_strikes, 0) as active_strikes FROM (SELECT " + $json.telegram_id + "::bigint as tid) AS input LEFT JOIN users u ON u.telegram_id = input.tid;" }}'

escalate_query = '={{ "INSERT INTO users (telegram_id, active_strikes, is_blocked, block_reason) VALUES (" + $json.telegram_id + "::bigint, 1, false, \'" + ($node[\'Postgres: Check User & Rate Limit\'].json.is_rate_limited ? \'RATE_LIMIT\' : \'INVALID_RUT\') + "\') ON CONFLICT (telegram_id) DO UPDATE SET active_strikes = users.active_strikes + 1, is_blocked = CASE WHEN users.active_strikes + 1 >= 3 THEN true ELSE users.is_blocked END, block_reason = CASE WHEN users.active_strikes + 1 >= 3 THEN \'REPEATED_VIOLATIONS\' ELSE users.block_reason END RETURNING active_strikes, is_blocked;" }}'

workflow = {
    "name": "02_Security_Firewall",
    "nodes": [
        {
            "parameters": {},
            "name": "Execute Workflow Trigger",
            "type": "n8n-nodes-base.executeWorkflowTrigger",
            "typeVersion": 1,
            "position": [200, 300],
            "credentials": {}
        },
        {
            "parameters": {
                "jsCode": "// Extract input from the Trigger\nconst inputData = $input.all()[0].json;\n\n// Aggressive Sanitization of telegram_id\n// We saw errors like '{999999999', so we strip everything except digits.\nlet raw_id = inputData.telegram_id;\n\n// Handle edge case where it might be an object\nif (typeof raw_id === 'object') {\n   try { raw_id = JSON.stringify(raw_id); } catch(e) { raw_id = ''; }\n}\n\n// Convert to string and keep ONLY digits\nlet telegram_id = String(raw_id || '').replace(/[^0-9]/g, '');\n\n// Fallback\nif (!telegram_id) {\n    telegram_id = '0'; 
    console.log(\"Warning: telegram_id was empty or malformed after sanitization:\", raw_id);\n}\n\nreturn [{\n    json: {\n        ...inputData,\n        telegram_id\n    }\n}];"
            },
            "name": "Code: Normalize Firewall Input",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [350, 300]
        },
        {
            "parameters": {
                "operation": "executeQuery",
                "query": log_query,
                "additionalFields": {}
            },
            "name": "Log Request",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 2.3,
            "position": [550, 300],
            "credentials": {
                "postgres": {
                    "id": "AutoAgenda Postgres"
                }
            }
        },
        {
            "parameters": {
                "operation": "executeQuery",
                "query": check_query,
                "additionalFields": {}
            },
            "name": "Postgres: Check User & Rate Limit",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 2.3,
            "position": [750, 300],
            "credentials": {
                "postgres": {
                    "id": "AutoAgenda Postgres"
                }
            }
        },
        {
            "parameters": {
                "jsCode": "// RUT Validation Logic (Chilean National ID) - Module 11\nfunction cleanRut(rut) {\n  return typeof rut === 'string' ? rut.replace(/[^0-9kK]/g, '') : '';\n}\n\nfunction validateRut(rut) {\n  if (!rut) return { isValid: true, clean: null, attempted: false }; 
\n  const clean = cleanRut(rut);\n  if (clean.length < 2) return { isValid: false, clean: clean, attempted: true };\n\n  const body = clean.slice(0, -1);\n  let dv = clean.slice(-1).toUpperCase();\n\n  let sum = 0;\n  let multiplier = 2;\n  for (let i = body.length - 1; i >= 0; i--) {\n    sum += parseInt(body.charAt(i)) * multiplier;\n    multiplier = multiplier === 7 ? 2 : multiplier + 1;\n  }\n\n  const expectedDvResult = 11 - (sum % 11);\n  let expectedDv = expectedDvResult === 11 ? '0' : expectedDvResult === 10 ? 'K' : expectedDvResult.toString();\n\n  return {\n    isValid: dv === expectedDv,\n    clean,\n    attempted: true\n  };\n}\n\n// Input handling for Code Node v2\nconst currentItem = $input.all()[0].json || {};\nlet text = currentItem.text_content || '';\n\nlet inputRut = null;\nconst rutRegex = /(\\d{1,3}(?:\\.\\d{3}){2}-[\\dkK]|\\d{7,8}-[\\dkK])/;\nconst match = text.match(rutRegex);\nif (match) inputRut = match[0];\n\nconst validation = validateRut(inputRut);\n\nreturn [{\n  json: {\n    ...currentItem,\n    rut_validation: validation\n  }\n}];"
            },
            "name": "Code: Validate RUT",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [950, 300]
        },
        {
            "parameters": {
                "conditions": {
                    "options": {
                        "caseSensitive": true,
                        "leftValue": "",
                        "typeValidation": "strict",
                        "version": 2
                    },
                    "conditions": [
                        {
                            "id": "blocked-check",
                            "leftValue": "={{ $json.is_blocked }}",
                            "rightValue": true,
                            "operator": {
                                "type": "boolean",
                                "operation": "true",
                                "singleValue": true
                            }
                        },
                        {
                            "id": "ratelimit-check",
                            "leftValue": "={{ $json.is_rate_limited }}",
                            "rightValue": true,
                            "operator": {
                                "type": "boolean",
                                "operation": "true",
                                "singleValue": true
                            }
                        },
                        {
                            "id": "rut-check",
                            "leftValue": "={{ $json.rut_validation.attempted && !$json.rut_validation.isValid }}",
                            "rightValue": true,
                            "operator": {
                                "type": "boolean",
                                "operation": "true",
                                "singleValue": true
                            }
                        }
                    ],
                    "combinator": "or"
                }
            },
            "name": "If: Violation Found?",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2,
            "position": [1150, 300]
        },
        {
            "parameters": {
                "operation": "executeQuery",
                "query": escalate_query,
                "additionalFields": {}
            },
            "name": "Postgres: Escalate Strike",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 2.3,
            "position": [1350, 450],
            "credentials": {
                "postgres": {
                    "id": "AutoAgenda Postgres"
                }
            }
        },
        {
            "parameters": {
                "jsCode": "return [{\n  json: {\n    security_status: \"REJECTED\",\n    reason: $input.all()[0].json.is_rate_limited ? 'RATE_LIMIT_EXCEEDED' : ($input.all()[0].json.is_blocked ? 'USER_BLOCKED' : 'INVALID_RUT')\n  }\n}];"
            },
            "name": "Set: Security Failure",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1550, 450]
        },
        {
            "parameters": {
                "jsCode": "return [{\n  json: { security_status: \"PASSED\" }\n}];"
            },
            "name": "Set: Security Success",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1550, 150]
        },
        {
            "parameters": {},
            "name": "Error Trigger",
            "type": "n8n-nodes-base.errorTrigger",
            "typeVersion": 1,
            "position": [900, 600]
        },
        {
            "parameters": {
                "jsCode": "return [{\n  json: {\n    security_status: \"ERROR\",\n    reason: \"INTERNAL_SYSTEM_ERROR\",\n    error_details: $input.all()[0].json.message || 'Unknown Error'\n  }\n}];"
            },
            "name": "Set: System Error",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1100, 600]
        }
    ],
    "connections": {
        "Execute Workflow Trigger": {
            "main": [[{"node": "Code: Normalize Firewall Input", "type": "main", "index": 0}]]
        },
        "Code: Normalize Firewall Input": {
            "main": [[{"node": "Log Request", "type": "main", "index": 0}]]
        },
        "Log Request": {
            "main": [[{"node": "Postgres: Check User & Rate Limit", "type": "main", "index": 0}]]
        },
        "Postgres: Check User & Rate Limit": {
            "main": [[{"node": "Code: Validate RUT", "type": "main", "index": 0}]]
        },
        "Code: Validate RUT": {
            "main": [[{"node": "If: Violation Found?", "type": "main", "index": 0}]]
        },
        "If: Violation Found?": {
            "main": [
                [{"node": "Postgres: Escalate Strike", "type": "main", "index": 0}],
                [{"node": "Set: Security Success", "type": "main", "index": 0}]
            ]
        },
        "Postgres: Escalate Strike": {
            "main": [[{"node": "Set: Security Failure", "type": "main", "index": 0}]]
        },
        "Error Trigger": {
            "main": [[{"node": "Set: System Error", "type": "main", "index": 0}]]
        }
    }
}

with open("workflows/02_Security_Firewall.json", "w") as f:
    json.dump(workflow, f, indent=4)

print("Workflow 02_Security_Firewall.json regenerated with FIXED Python string escaping.")
