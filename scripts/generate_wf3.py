import json

workflow = {
    "name": "03_Availability_Engine",
    "nodes": [
        {
            "parameters": {},
            "name": "Execute Workflow Trigger",
            "type": "n8n-nodes-base.executeWorkflowTrigger",
            "typeVersion": 1,
            "position": [100, 300]
        },
        {
            "parameters": {
                "jsCode": "// ⚒️ SECURITY & VALIDATION LAYER (Zod-style)\n// -----------------------------------------\nconst items = $input.all();\nif (!items || items.length === 0 || !items[0].json) {\n    return [{ json: { error: \"VALIDATION_FAILED\", details: [\"Empty input\"] } }];\n}\n\nconst input = items[0].json;\nconst errors = [];\n\n// 1. Validate UUID (Professional ID)\nconst uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;\nif (!input.professional_id || !uuidRegex.test(input.professional_id)) {\n    errors.push(\"Invalid professional_id: Must be a valid UUID\");\n}\n\n// 2. Validate Telegram ID (Context for IDOR)\nif (!input.telegram_id || isNaN(parseInt(input.telegram_id))) {\n    // Ideally required\n}\n\n// 3. Validate Dates (Real Calendar Check)\nfunction isValidDate(dateString) {\n    if (!dateString || !/^\\d{4}-\\d{2}-\\d{2}$/.test(dateString)) return false;\n    const date = new Date(dateString);\n    const timestamp = date.getTime();\n    if (typeof timestamp !== 'number' || Number.isNaN(timestamp)) return false;\n    return date.toISOString().startsWith(dateString);\n}\n\nconst start_date = input.start_date || new Date().toISOString().split('T')[0];\nconst end_date = input.end_date || new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0];\n\nif (!isValidDate(start_date)) errors.push(\"Invalid start_date (Real date required YYYY-MM-DD)\");\nif (!isValidDate(end_date)) errors.push(\"Invalid end_date (Real date required YYYY-MM-DD)\");\n\n// 4. Security Decision\nif (errors.length > 0) {\n    return [\n        { json: { error: \"VALIDATION_FAILED\", details: errors, status: 400 } }\n    ];\n}\n\n// 5. Pass Sanitized Data\nreturn [{\n    json: {\n        professional_id: input.professional_id,\n        telegram_id: input.telegram_id || 0,\n        start_date: start_date,\n        end_date: end_date\n    }\n}];"
            },
            "name": "Code: Validate Input",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [300, 300]
        },
        {
            "parameters": {
                "conditions": {
                    "options": {
                        "caseSensitive": True,
                        "leftValue": "",
                        "rightValue": "",
                        "version": 2
                    },
                    "conditions": [
                        {
                            "id": "1111",
                            "leftValue": "={{ $json.error }}",
                            "rightValue": "VALIDATION_FAILED",
                            "operator": {
                                "type": "string",
                                "name": "exists"
                            }
                        }
                    ],
                    "combinator": "and"
                }
            },
            "name": "If: Validation Failed",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2,
            "position": [500, 300]
        },
        {
            "parameters": {
                "values": {
                    "string": [
                        {
                            "name": "error",
                            "value": "={{ $json.error }}"
                        },
                        {
                            "name": "details",
                            "value": "={{ $json.details }}"
                        }
                    ]
                }
            },
            "name": "Stop: Invalid Request",
            "type": "n8n-nodes-base.set",
            "typeVersion": 1,
            "position": [500, 500]
        },
        {
            "parameters": {
                "operation": "executeQuery",
                "query": "SELECT \n    p.id as professional_id,\n    p.google_calendar_id,\n    t.config->>'timezone' as timezone,\n    s.day_of_week,\n    s.start_time,\n    s.end_time,\n    s.slot_duration_minutes\nFROM professionals p\nJOIN tenants t ON p.tenant_id = t.id\nJOIN schedules s ON s.professional_id = p.id\nWHERE p.id = $1::uuid \n  AND p.is_active = true;",
                "additionalFields": {
                    "queryParams": "={{ $json.professional_id }}"
                }
            },
            "name": "Postgres: Get Schedule Rules",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 1,
            "position": [750, 300],
            "credentials": {
                "postgres": {
                    "id": "AutoAgenda Postgres",
                    "name": "AutoAgenda Postgres"
                }
            }
        },
        {
            "parameters": {
                "operation": "executeQuery",
                "query": "SELECT \n    start_time, \n    end_time \nFROM appointments \nWHERE \n    professional_id = $1::uuid \n    AND status NOT IN ('cancelled_user', 'cancelled_prof')\n    AND start_time >= $2::timestamptz \n    AND end_time <= $3::timestamptz;",
                "additionalFields": {
                    "queryParams": "={{ $json.professional_id.toString() }}, {{ $node['Code: Validate Input'].json.start_date.toString() }}, {{ $node['Code: Validate Input'].json.end_date.toString() }}"
                }
            },
            "name": "Postgres: Get Internal Busy",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 1,
            "position": [950, 300],
            "credentials": {
                "postgres": {
                    "id": "AutoAgenda Postgres",
                    "name": "AutoAgenda Postgres"
                }
            }
        },
        {
            "parameters": {
                "resource": "event",
                "operation": "getAll",
                "calendarId": "={{ $node['Postgres: Get Schedule Rules'].json.google_calendar_id || 'primary' }}",
                "returnAll": True,
                "options": {
                    "singleEvents": True,
                    "timeMin": "={{ $node['Code: Validate Input'].json.start_date }}T00:00:00Z",
                    "timeMax": "={{ $node['Code: Validate Input'].json.end_date }}T23:59:59Z"
                }
            },
            "name": "Google Calendar: Get Events",
            "type": "n8n-nodes-base.googleCalendar",
            "typeVersion": 1,
            "position": [1150, 300],
            "credentials": {
                "googleCalendarOAuth2Api": {
                    "id": "Google Calendar AutoAgenda",
                    "name": "Google Calendar AutoAgenda"
                }
            },
            "continueOnFail": True
        },
        {
            "parameters": {
                "jsCode": "// Availability Engine Core Logic (v2.6 - Security Hardened)\nconst moment = require('moment-timezone');\n\nconst scheduleItems = $input.all('Postgres: Get Schedule Rules');\nconst internalBusyItems = $input.all('Postgres: Get Internal Busy');\nconst gcalItems = $input.all('Google Calendar: Get Events');\n\nif (!scheduleItems || scheduleItems.length === 0) {\n    return [{ json: { slots: [], error: 'NO_SCHEDULE_DEFINED' } }];\n}\n\nconst timezone = scheduleItems[0].json.timezone || 'America/Santiago'; \nconst slotDuration = scheduleItems[0].json.slot_duration_minutes || 30;\nconst now = moment.tz(timezone);\nconst earliestAllowed = now.clone().add(2, 'hours');\n\nconst validContext = $node['Code: Validate Input'].json;\nconst queryStart = moment.tz(`${validContext.start_date}T00:00:00`, timezone);\nconst queryEnd = moment.tz(`${validContext.end_date}T23:59:59`, timezone);\n\nlet busyIntervals = [];\n\nif (internalBusyItems) {\n    internalBusyItems.forEach(item => {\n        if (item.json.start_time) {\n            busyIntervals.push({\n                start: moment(item.json.start_time).valueOf(),\n                end: moment(item.json.end_time).valueOf()\n            });\n        }\n    });\n}\n\nif (gcalItems) {\n    gcalItems.forEach(item => {\n        const event = item.json;\n        if (event.status === 'cancelled') return;\n        let start, end;\n        if (event.start && event.start.dateTime) {\n            start = moment(event.start.dateTime).valueOf();\n            end = moment(event.end.dateTime).valueOf();\n        } else if (event.start && event.start.date) {\n            start = moment(event.start.date).valueOf();\n            end = moment(event.end.date).add(1, 'day').valueOf();\n        }\n        if (start && end) busyIntervals.push({ start, end });\n    });\n}\n\nlet slots = [];\nlet currentDay = queryStart.clone();\nwhile (currentDay.isSameOrBefore(queryEnd)) {\n    const dbDay = currentDay.day();\n    const dailyRules = scheduleItems.filter(r => r.json.day_of_week === dbDay);\n\n    dailyRules.forEach(rule => {\n        let slotStart = moment.tz(`${currentDay.format('YYYY-MM-DD')} ${rule.json.start_time}`, timezone);\n        const ruleEnd = moment.tz(`${currentDay.format('YYYY-MM-DD')} ${rule.json.end_time}`, timezone);\n        \n        while (slotStart.clone().add(slotDuration, 'minutes').isSameOrBefore(ruleEnd)) {\n            const slotEnd = slotStart.clone().add(slotDuration, 'minutes');\n            const sVal = slotStart.valueOf();\n            const eVal = slotEnd.valueOf();\n\n            if (slotStart.isAfter(earliestAllowed)) {\n                const hasCollision = busyIntervals.some(b => (b.start < eVal && b.end > sVal));\n                if (!hasCollision) {\n                    slots.push({\n                        start: slotStart.format(),\n                        end: slotEnd.format(),\n                        start_pretty: slotStart.locale('es').format('dddd D [de] MMMM, HH:mm')\n                    });\n                }\n            }\n            slotStart.add(slotDuration, 'minutes');\n        }\n    });\n    currentDay.add(1, 'day');\n}\n\nconst response = {\n    slots: slots,\n    count: slots.length,\n    debug_info: {\n        queried_date: queryStart.format('YYYY-MM-DD'),\n        timezone: timezone,\n        rules_found: scheduleItems.length,\n        busy_internal: internalBusyItems.length,\n        busy_gcal: gcalItems.length,\n        calc_time: new Date().toISOString()\n    }\n};\n\nreturn [{ json: response }];" 
            },
            "name": "Code: Calculate Availability",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1350, 300]
        }
    ],
    "connections": {
        "Execute Workflow Trigger": {
            "main": [[{"node": "Code: Validate Input", "type": "main", "index": 0}]]
        },
        "Code: Validate Input": {
            "main": [[{"node": "If: Validation Failed", "type": "main", "index": 0}]]
        },
        "If: Validation Failed": {
            "main": [
                [{"node": "Stop: Invalid Request", "type": "main", "index": 0}],
                [{"node": "Postgres: Get Schedule Rules", "type": "main", "index": 0}]
            ]
        },
        "Postgres: Get Schedule Rules": {
            "main": [[{"node": "Postgres: Get Internal Busy", "type": "main", "index": 0}]]
        },
        "Postgres: Get Internal Busy": {
            "main": [[{"node": "Google Calendar: Get Events", "type": "main", "index": 0}]]
        },
        "Google Calendar: Get Events": {
            "main": [[{"node": "Code: Calculate Availability", "type": "main", "index": 0}]]
        }
    }
}

with open("workflows/03_Availability_Engine.json", "w") as f:
    json.dump(workflow, f, indent=4)