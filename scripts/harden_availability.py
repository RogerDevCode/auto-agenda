import json

# Workflow Definition
workflow = {
    "name": "03_Availability_Engine",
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
                "jsCode": "// Initialize Availability Context\nconst inputData = $input.all()[0].json || {};\n\n// Defaults\nconst now = new Date();\nconst startDate = inputData.start_date || now.toISOString().split('T')[0]; // Today\nconst nextWeek = new Date(now);\nnextWeek.setDate(now.getDate() + 7);\nconst endDate = inputData.end_date || nextWeek.toISOString().split('T')[0]; // +7 days\n\nreturn [{\n    json: {\n        requested_professional_id: inputData.professional_id || null,\n        start_date: startDate,\n        end_date: endDate,\n        user_timezone: 'America/Santiago' // Hardcoded for now\n    }\n}];"
            },
            "name": "Code: Init Context",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [400, 300]
        },
        {
            "parameters": {
                "operation": "executeQuery",
                "query": "SELECT id, name, google_calendar_id, tenant_id FROM professionals LIMIT 1;",
                "additionalFields": {}
            },
            "name": "Postgres: Find Professional",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 2.3,
            "position": [600, 300],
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
                "query": "={{ \"SELECT s.day_of_week, s.start_time, s.end_time, s.slot_duration_minutes, t.config->>'timezone' as timezone FROM schedules s JOIN professionals p ON s.professional_id = p.id JOIN tenants t ON p.tenant_id = t.id WHERE p.id = '" + $('Postgres: Find Professional').item.json.id + "'::uuid;\" }}",
                "additionalFields": {}
            },
            "name": "Postgres: Get Schedule Rules",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 2.3,
            "position": [800, 300],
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
                "query": "={{ \"SELECT start_time, end_time FROM appointments WHERE professional_id = '" + $('Postgres: Find Professional').item.json.id + "'::uuid AND status NOT IN ('cancelled_user', 'cancelled_prof') AND start_time >= '" + $('Code: Init Context').item.json.start_date + "'::timestamptz AND end_time <= '" + $('Code: Init Context').item.json.end_date + "'::timestamptz;\" }}",
                "additionalFields": {}
            },
            "name": "Postgres: Get Internal Busy",
            "type": "n8n-nodes-base.postgres",
            "typeVersion": 2.3,
            "position": [1000, 300],
            "credentials": {
                "postgres": {
                    "id": "AutoAgenda Postgres",
                    "name": "AutoAgenda Postgres"
                }
            }
        },
        {
            "parameters": {
                "resource": "calendar",
                "operation": "get",
                "calendarId": "={{ $('Postgres: Find Professional').item.json.google_calendar_id || 'primary' }}",
                "range": {
                    "timeMin": "={{ $('Code: Init Context').item.json.start_date }}T00:00:00Z",
                    "timeMax": "={{ $('Code: Init Context').item.json.end_date }}T23:59:59Z"
                },
                "options": {
                    "singleEvents": True
                }
            },
            "name": "Google Calendar: Get Events",
            "type": "n8n-nodes-base.googleCalendar",
            "typeVersion": 2,
            "position": [1200, 300],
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
                "jsCode": "// Availability Calculation Logic (Simplified for Hardening)\nconst moment = require('moment-timezone');\n\nconst professional = $('Postgres: Find Professional').item.json;\nconst rules = $('Postgres: Get Schedule Rules').all().map(i => i.json);\nconst internalBusy = $('Postgres: Get Internal Busy').all().map(i => i.json);\nconst gcalBusy = $('Google Calendar: Get Events').all().length > 0 ? $('Google Calendar: Get Events').all()[0].json.items : [];\n\nconst context = $('Code: Init Context').item.json;\nconst timezone = rules.length > 0 ? rules[0].timezone : 'America/Santiago';\n\n// Build Busy Intervals\nlet busySpans = [];\n\n// Internal\ninternalBusy.forEach(b => {\n    busySpans.push({\n        start: moment(b.start_time).valueOf(),\n        end: moment(b.end_time).valueOf()\n    });\n});\n\n// GCal\nif (gcalBusy) {\n    gcalBusy.forEach(e => {\n        if (e.status === 'cancelled') return;\n        let s, end;\n        if (e.start.dateTime) {\n            s = moment(e.start.dateTime).valueOf();\n            end = moment(e.end.dateTime).valueOf();\n        } else if (e.start.date) {\n            s = moment(e.start.date).valueOf();\n            end = moment(e.end.date).add(1, 'day').valueOf(); // All day\n        }\n        if (s && end) busySpans.push({start: s, end: end});\n    });\n}\n\n// Generate Slots\nlet slots = [];\nconst slotDuration = rules.length > 0 ? rules[0].slot_duration_minutes : 30;\nconst startDay = moment.tz(context.start_date, timezone);\nconst endDay = moment.tz(context.end_date, timezone);\n\n// For each day in range\nfor (let m = startDay.clone(); m.isBefore(endDay); m.add(1, 'day')) {\n    const dayOfWeek = m.day(); // 0 = Sun\n    // Find rule for this day\n    const rule = rules.find(r => r.day_of_week === dayOfWeek);\n    \n    if (rule) {\n        // Create slots for this day\n        let ruleStart = moment.tz(`${m.format('YYYY-MM-DD')} ${rule.start_time}`, timezone);\n        let ruleEnd = moment.tz(`${m.format('YYYY-MM-DD')} ${rule.end_time}`, timezone);\n        \n        while (ruleStart.clone().add(slotDuration, 'minutes').isSameOrBefore(ruleEnd)) {\n            const slotStart = ruleStart.valueOf();\n            const slotEnd = ruleStart.clone().add(slotDuration, 'minutes').valueOf();\n            \n            // Conflict Check\n            const isBusy = busySpans.some(busy => {\n                return (slotStart < busy.end && slotEnd > busy.start);\n            });\n            \n            if (!isBusy) {\n                slots.push({\n                    start: ruleStart.format(),\n                    start_pretty: ruleStart.format('dddd HH:mm'),\n                    date: ruleStart.format('YYYY-MM-DD'),\n                    time: ruleStart.format('HH:mm')\n                });\n            }\n            \n            ruleStart.add(slotDuration, 'minutes');\n        }\n    }\n}\n\nreturn [{\n    json: {\n        available_slots: slots,\n        professional_name: professional.name,\n        total_slots: slots.length\n    }\n}];"
            },
            "name": "Code: Calculate Slots",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1400, 300]
        },
        {
            "parameters": {
                "chatId": "={{ $('Execute Workflow Trigger').item.json.telegram_id || 5391760292 }}",
                "text": "={{ \"📅 **Horarios Disponibles para " + $json.professional_name + "**\n\n" + $json.available_slots.slice(0, 10).map(s => \"• " + s.start_pretty).join(\"\n\") + "\n\n(Mostrando primeros 10)\" }}",
                "additionalFields": {
                    "parse_mode": "Markdown"
                }
            },
            "name": "Telegram: Send Slots",
            "type": "n8n-nodes-base.telegram",
            "typeVersion": 1.1,
            "position": [1600, 300],
            "credentials": {
                "telegramApi": {
                    "id": "Telegram Bot AutoAgenda",
                    "name": "Telegram Bot AutoAgenda"
                }
            }
        }
    ],
    "connections": {
        "Execute Workflow Trigger": {
            "main": [[{"node": "Code: Init Context", "type": "main", "index": 0}]]
        },
        "Code: Init Context": {
            "main": [[{"node": "Postgres: Find Professional", "type": "main", "index": 0}]]
        },
        "Postgres: Find Professional": {
            "main": [[{"node": "Postgres: Get Schedule Rules", "type": "main", "index": 0}]]
        },
        "Postgres: Get Schedule Rules": {
            "main": [[{"node": "Postgres: Get Internal Busy", "type": "main", "index": 0}]]
        },
        "Postgres: Get Internal Busy": {
            "main": [[{"node": "Google Calendar: Get Events", "type": "main", "index": 0}]]
        },
        "Google Calendar: Get Events": {
            "main": [[{"node": "Code: Calculate Slots", "type": "main", "index": 0}]]
        },
        "Code: Calculate Slots": {
            "main": [[{"node": "Telegram: Send Slots", "type": "main", "index": 0}]]
        }
    }
}

with open("workflows/03_Availability_Engine.json", "w") as f:
    json.dump(workflow, f, indent=4)

print("Workflow 03_Availability_Engine.json rebuilt with linear chain and direct SQL.")
