import json

# JS Code Blocks (Clean & Safe)
js_validate = """
const items = $input.all();
const errors = [];

if (!items || items.length === 0 || !items[0].json) {
    return [{ json: { error: "VALIDATION_FAILED", details: ["Empty input"], status: 400 } }];
}

const input = items[0].json;

// 1. UUID Validation
const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
if (!input.professional_id || !UUID_REGEX.test(input.professional_id)) errors.push("Invalid professional_id");
if (!input.user_id || !UUID_REGEX.test(input.user_id)) errors.push("Invalid user_id");
if (input.service_id && !UUID_REGEX.test(input.service_id)) errors.push("Invalid service_id");

// 2. Date Validation
const start = new Date(input.start_time);
const end = new Date(input.end_time);

if (isNaN(start.getTime())) errors.push("Invalid start_time ISO format");
if (isNaN(end.getTime())) errors.push("Invalid end_time ISO format");
if (start >= end) errors.push("start_time must be before end_time");

if (errors.length > 0) {
    return [{ json: { error: "VALIDATION_FAILED", details: errors, status: 400 } }];
}

return [{ json: input }];
"""

js_response = """
const booking = $('Postgres: Create Booking').first().json;
const gcalStatus = 'synced_or_skipped';

return [{
    json: {
        status: 'SUCCESS',
        message: 'Appointment confirmed',
        booking_id: booking.id,
        time: {
            start: booking.start_time,
            end: booking.end_time
        },
        sync_status: gcalStatus
    }
}];
"""

# Workflow Structure
workflow = {
  "name": "04_Booking_Transaction",
  "nodes": [
    {
      "parameters": {},
      "id": "trigger_node",
      "name": "Execute Workflow Trigger",
      "type": "n8n-nodes-base.executeWorkflowTrigger",
      "typeVersion": 1,
      "position": [480, 400]
    },
    {
      "parameters": {
        "jsCode": js_validate
      },
      "id": "validate_input",
      "name": "Code: Validate Input",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [700, 400]
    },
    {
      "parameters": {
        "conditions": {
          "options": {
            "caseSensitive": True,
            "version": 2
          },
          "conditions": [
            {
              "id": "val_failed",
              "leftValue": "={{ $json.error }}",
              "rightValue": "",
              "operator": {
                "type": "string",
                "operation": "exists"
              }
            }
          ],
          "combinator": "and"
        }
      },
      "id": "check_validation",
      "name": "If: Validation Failed?",
      "type": "n8n-nodes-base.if",
      "typeVersion": 2,
      "position": [920, 400]
    },
    {
      "parameters": {
        "operation": "executeQuery",
        "query": "SELECT id, name, email, google_calendar_id, tenant_id FROM professionals WHERE id = $1::uuid;",
        "options": {
          "queryReplacement": "={{ [$json.professional_id] }}"
        }
      },
      "id": "get_prof_details",
      "name": "Postgres: Get Professional Config",
      "type": "n8n-nodes-base.postgres",
      "typeVersion": 2.5,
      "position": [1140, 300],
      "credentials": {
        "postgres": {
          "id": "qH1L0vQH5JsbGTeR",
          "name": "AutoAgenda Postgres"
        }
      }
    },
    {
      "parameters": {
        "operation": "executeQuery",
        "query": "SELECT COUNT(*) as conflict_count FROM appointments WHERE professional_id = $1::uuid AND status IN ('confirmed', 'pending') AND ((start_time < $3::timestamptz AND end_time > $2::timestamptz));",
        "options": {
          "queryReplacement": "={{ [ $('Code: Validate Input').first().json.professional_id, $('Code: Validate Input').first().json.start_time, $('Code: Validate Input').first().json.end_time ] }}"
        }
      },
      "id": "check_conflicts",
      "name": "Postgres: Check Conflicts",
      "type": "n8n-nodes-base.postgres",
      "typeVersion": 2.5,
      "position": [1360, 300],
      "credentials": {
        "postgres": {
          "id": "qH1L0vQH5JsbGTeR",
          "name": "AutoAgenda Postgres"
        }
      }
    },
    {
      "parameters": {
        "conditions": {
          "options": {
            "version": 2
          },
          "conditions": [
            {
              "id": "is_conflict",
              "leftValue": "={{ $json.conflict_count }}",
              "rightValue": 0,
              "operator": {
                "type": "number",
                "operation": "gt"
              }
            }
          ],
          "combinator": "and"
        }
      },
      "id": "if_conflict",
      "name": "If: Conflict?",
      "type": "n8n-nodes-base.if",
      "typeVersion": 2,
      "position": [1580, 300]
    },
    {
      "parameters": {
        "operation": "executeQuery",
        "query": "INSERT INTO appointments (tenant_id, professional_id, user_id, service_id, start_time, end_time, status) VALUES ($1::uuid, $2::uuid, $3::uuid, $4::uuid, $5::timestamptz, $6::timestamptz, 'confirmed') RETURNING id, start_time, end_time, status;",
        "options": {
          "queryReplacement": "={{ [ $('Postgres: Get Professional Config').first().json.tenant_id, $('Code: Validate Input').first().json.professional_id, $('Code: Validate Input').first().json.user_id, $('Code: Validate Input').first().json.service_id || null, $('Code: Validate Input').first().json.start_time, $('Code: Validate Input').first().json.end_time ] }}"
        }
      },
      "id": "create_booking",
      "name": "Postgres: Create Booking",
      "type": "n8n-nodes-base.postgres",
      "typeVersion": 2.5,
      "position": [1800, 420],
      "credentials": {
        "postgres": {
          "id": "qH1L0vQH5JsbGTeR",
          "name": "AutoAgenda Postgres"
        }
      }
    },
    {
      "parameters": {
        "conditions": {
          "options": {
            "version": 2
          },
          "conditions": [
            {
              "id": "has_gcal_id",
              "leftValue": "={{ $('Postgres: Get Professional Config').first().json.google_calendar_id }}",
              "rightValue": "",
              "operator": {
                "type": "string",
                "operation": "isNotEmpty"
              }
            }
          ],
          "combinator": "and"
        }
      },
      "id": "check_gcal",
      "name": "If: Has GCal ID?",
      "type": "n8n-nodes-base.if",
      "typeVersion": 2,
      "position": [2020, 420]
    },
    {
      "parameters": {
        "resource": "calendar",
        "operation": "create",
        "calendar": {
          "__rl": True,
          "mode": "id",
          "value": "={{ $('Postgres: Get Professional Config').first().json.google_calendar_id }}"
        },
        "start": "={{ $('Code: Validate Input').first().json.start_time }}",
        "end": "={{ $('Code: Validate Input').first().json.end_time }}",
        "options": {
          "summary": "={{ $('Code: Validate Input').first().json.event_title || 'AutoAgenda Appointment' }}",
          "description": "Booked via AutoAgenda"
        }
      },
      "id": "gcal_create",
      "name": "Google Calendar: Create Event",
      "type": "n8n-nodes-base.googleCalendar",
      "typeVersion": 1.3,
      "position": [2240, 320],
      "credentials": {
        "googleCalendarOAuth2Api": {
          "id": "XqQSt3whzQJtRNhO",
          "name": "Google Calendar account"
        }
      },
      "continueOnFail": True
    },
    {
      "parameters": {},
      "id": "skip_gcal",
      "name": "Skip GCal",
      "type": "n8n-nodes-base.noOp",
      "typeVersion": 1,
      "position": [2240, 520]
    },
    {
      "parameters": {
        "mode": "chooseBranch"
      },
      "id": "merge_gcal",
      "name": "Merge: Finalize",
      "type": "n8n-nodes-base.merge",
      "typeVersion": 3,
      "position": [2460, 420]
    },
    {
      "parameters": {
        "jsCode": js_response
      },
      "id": "success_response",
      "name": "Return: Success",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [2680, 420]
    },
    {
      "parameters": {
        "assignments": {
          "assignments": [
            {
              "id": "err_msg",
              "name": "error",
              "value": "CONFLICT_DETECTED",
              "type": "string"
            },
            {
              "id": "desc",
              "name": "message",
              "value": "The selected slot is no longer available.",
              "type": "string"
            }
          ]
        }
      },
      "id": "fail_conflict",
      "name": "Return: Conflict Error",
      "type": "n8n-nodes-base.set",
      "typeVersion": 3.4,
      "position": [1800, 200]
    },
    {
      "parameters": {
        "assignments": {
          "assignments": [
            {
              "id": "err_msg",
              "name": "error",
              "value": "VALIDATION_FAILED",
              "type": "string"
            },
            {
              "id": "desc",
              "name": "details",
              "value": "={{ $json.details }}",
              "type": "array"
            }
          ]
        }
      },
      "id": "fail_validation",
      "name": "Return: Validation Error",
      "type": "n8n-nodes-base.set",
      "typeVersion": 3.4,
      "position": [1140, 560]
    }
  ],
  "connections": {
    "Execute Workflow Trigger": {
      "main": [[{"node": "Code: Validate Input", "type": "main", "index": 0}]]
    },
    "Code: Validate Input": {
      "main": [[{"node": "If: Validation Failed?", "type": "main", "index": 0}]]
    },
    "If: Validation Failed?": {
      "main": [
        [{"node": "Return: Validation Error", "type": "main", "index": 0}],
        [{"node": "Postgres: Get Professional Config", "type": "main", "index": 0}]
      ]
    },
    "Postgres: Get Professional Config": {
      "main": [[{"node": "Postgres: Check Conflicts", "type": "main", "index": 0}]]
    },
    "Postgres: Check Conflicts": {
      "main": [[{"node": "If: Conflict?", "type": "main", "index": 0}]]
    },
    "If: Conflict?": {
      "main": [
        [{"node": "Return: Conflict Error", "type": "main", "index": 0}],
        [{"node": "Postgres: Create Booking", "type": "main", "index": 0}]
      ]
    },
    "Postgres: Create Booking": {
      "main": [[{"node": "If: Has GCal ID?", "type": "main", "index": 0}]]
    },
    "If: Has GCal ID?": {
      "main": [
        [{"node": "Google Calendar: Create Event", "type": "main", "index": 0}],
        [{"node": "Skip GCal", "type": "main", "index": 0}]
      ]
    },
    "Google Calendar: Create Event": {
      "main": [[{"node": "Merge: Finalize", "type": "main", "index": 0}]]
    },
    "Skip GCal": {
      "main": [[{"node": "Merge: Finalize", "type": "main", "index": 1}]]
    },
    "Merge: Finalize": {
      "main": [[{"node": "Return: Success", "type": "main", "index": 0}]]
    }
  },
  "settings": {
    "executionOrder": "v1"
  }
}

with open('workflows/04_Booking_Transaction.json', 'w') as f:
    json.dump(workflow, f, indent=2)
