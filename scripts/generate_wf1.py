import json

# --- JAVASCRIPT BLOCKS (Clean & Escaped) ---

# 1. Normalize Input (Standard Gateway Logic)
js_normalize = """
const inputData = $input.all()[0].json;
const body = inputData.body || inputData;
const message = body.message;
const callback = body.callback_query;

let type = 'unknown';
let telegram_id = 0;
let text_content = '';
let action_data = '';
let user_name = '';
let chat_id = 0;

if (callback && callback.from) {
    type = 'callback';
    telegram_id = parseInt(callback.from.id, 10) || 0;
    chat_id = callback.message && callback.message.chat ? parseInt(callback.message.chat.id, 10) : telegram_id;
    const firstName = String(callback.from.first_name || '').replace(/[<>"']/g, '');
    const lastName = String(callback.from.last_name || '').replace(/[<>"']/g, '');
    user_name = `${firstName} ${lastName}`.trim();
    action_data = String(callback.data || '').substring(0, 200).replace(/[';"\\]/g, '');
    text_content = callback.message && callback.message.text ? String(callback.message.text).substring(0, 4096) : '';
} else if (message && message.from) {
    telegram_id = parseInt(message.from.id, 10) || 0;
    chat_id = message.chat ? parseInt(message.chat.id, 10) : telegram_id;
    const firstName = String(message.from.first_name || '').replace(/[<>"']/g, '');
    const lastName = String(message.from.last_name || '').replace(/[<>"']/g, '');
    user_name = `${firstName} ${lastName}`.trim();
    text_content = String(message.text || '').substring(0, 4096);
    type = text_content.startsWith('/') ? 'command' : 'text';
} else {
    return [{ json: { error: 'INVALID_PAYLOAD', telegram_id: '0', type: 'unknown' } }];
}

return [{ json: { telegram_id: telegram_id.toString(), chat_id: chat_id.toString(), user_name: user_name, type: type, text_content: text_content, action_data: action_data, raw_update_id: body.update_id || 0 } }];
"""

# 2. Merge Context (Combine Security + Input)
js_merge = """
const data = $('Code: Normalize Input').first().json;
const security = $input.first().json;
return [{ json: { ...data, ...security } }];
"""

# 3. Router Type (Switch)
js_router_type = """
const data = $input.first().json;
const type = data.type;
if (type === 'command') return [{ json: data }];
if (type === 'callback') return [null, { json: data }];
return [null, null, { json: data }];
"""

# 4. Parse Command
js_parse_command = """
const context = $input.first().json;
const command = context.text_content.toLowerCase().trim().split(' ')[0];
const commands = { '/start': 'welcome', '/help': 'help', '/ayuda': 'help', '/disponibilidad': 'check_availability', '/reservar': 'check_availability' };
const intent = commands[command] || 'unknown';
return [{ json: { ...context, intent: intent } }];
"""

# 5. Router Command
js_router_command = """
const data = $input.first().json;
const intent = data.intent;
if (intent === 'welcome') return [ { json: data } ];
if (intent === 'help') return [ null, { json: data } ];
if (intent === 'check_availability') return [ null, null, { json: data } ];
return [ null, null, null, { json: data } ];
"""

# 6. Prep Availability (Logic to get next valid days)
js_prep_avail = """
const context = $input.first().json;
const PROFESSIONAL_ID = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4'; 

// Calculate for tomorrow
const d = new Date();
d.setDate(d.getDate() + 1); 
const targetDate = d.toISOString().split('T')[0];

return [{
    json: {
        professional_id: PROFESSIONAL_ID, 
        telegram_id: context.telegram_id,
        chat_id: context.chat_id,
        start_date: targetDate,
        end_date: targetDate
    }
}];
"""

# 7. Format Buttons (The UI Logic)
js_format_buttons = """
const availData = $input.first().json;
const context = $('Code: Parse Command').first().json;

if (availData.error || !availData.slots || availData.slots.length === 0) {
    return [{ json: { chat_id: context.chat_id, text: "😔 No encontré horarios para mañana. Intenta otro día.", reply_markup: {} } }];
}

const slots = availData.slots.slice(0, 8);
const buttons = slots.map(slot => {
    // Payload: book|START_ISO|END_ISO
    const payload = `book|${slot.start}|${slot.end}`;
    return { text: `🕒 ${slot.time}`, callback_data: payload };
});

const keyboard = [];
for (let i = 0; i < buttons.length; i += 2) {
    keyboard.push(buttons.slice(i, i + 2));
}

return [{
    json: {
        chat_id: context.chat_id,
        text: `📅 *Horarios para ${availData.slots[0].date}*\nSelecciona para reservar:`,
        reply_markup: { inline_keyboard: keyboard }
    }
}];
"""

# 8. Process Callback
js_process_callback = """
const context = $input.first().json;
const data = context.action_data || '';
const parts = data.split('|');

if (parts[0] === 'book' && parts.length === 3) {
    return [{
        json: {
            action: 'book',
            user_id: context.user_id,
            professional_id: '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
            service_id: '0833b301-4b02-44f4-92a4-f862575f5f6c',
            start_time: parts[1],
            end_time: parts[2],
            chat_id: context.chat_id
        }
    }];
}
return [{ json: { action: 'unknown', chat_id: context.chat_id } }];
"""

# 9. Format Booking Response
js_format_response = """
const result = $input.first().json;
const context = $('Code: Process Callback').first().json;

let message = "";
if (result.status === 'SUCCESS') {
    message = `✅ *¡Reserva Confirmada!*\n\n🆔 ID: 
${result.booking_id}
🗓 ${result.time.start}`;
} else {
    message = `❌ *Error al reservar*\n\n${result.message || 'Intenta nuevamente'}`;
}

return [{ json: { chat_id: context.chat_id, text: message } }];
"""

# --- WORKFLOW DEFINITION ---

workflow = {
  "name": "01_Telegram_Gateway",
  "nodes": [
    {
      "parameters": {
        "httpMethod": "POST",
        "path": "telegram",
        "options": {}
      },
      "id": "webhook",
      "name": "Telegram Webhook",
      "type": "n8n-nodes-base.webhook",
      "typeVersion": 2,
      "position": [220, 400],
      "webhookId": "telegram-inbound"
    },
    {
      "parameters": {
        "jsCode": js_normalize
      },
      "id": "normalize",
      "name": "Code: Normalize Input",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [440, 400]
    },
    {
      "parameters": {
        "workflowId": "SJmdilLwF2IV7X9l",
        "workflowInputs": {
          "mappingMode": "defineBelow",
          "value": {
            "telegram_id": "={{ $json.telegram_id }}",
            "text_content": "={{ $json.text_content }}"
          }
        }
      },
      "id": "firewall",
      "name": "Exec: Security Firewall",
      "type": "n8n-nodes-base.executeWorkflow",
      "typeVersion": 1.1,
      "position": [660, 400]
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
              "id": "sec_check",
              "leftValue": "={{ $json.security_status }}",
              "rightValue": "PASSED",
              "operator": {
                "type": "string",
                "operation": "equals"
              }
            }
          ],
          "combinator": "and"
        }
      },
      "id": "check_security",
      "name": "If: Security Passed?",
      "type": "n8n-nodes-base.if",
      "typeVersion": 2,
      "position": [880, 400]
    },
    {
      "parameters": {
        "jsCode": js_merge
      },
      "id": "merge_context",
      "name": "Code: Merge Context",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [1100, 400]
    },
    {
      "parameters": {
        "jsCode": js_router_type
      },
      "id": "router_type",
      "name": "Switch: Type",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [1320, 400]
    },
    {
      "parameters": {
        "jsCode": js_parse_command
      },
      "id": "parse_command",
      "name": "Code: Parse Command",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [1540, 300]
    },
    {
      "parameters": {
        "jsCode": js_router_command
      },
      "id": "router_command",
      "name": "Switch: Command",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [1760, 300]
    },
    {
      "parameters": {
        "chatId": "={{ $json.chat_id }}",
        "text": "👋 *¡Hola! Soy AutoAgenda.*\n\nPuedo ayudarte a gestionar tus citas de manera rápida y segura.\n\nEscribe /ayuda para ver qué puedo hacer.",
        "additionalFields": {
          "parse_mode": "Markdown"
        }
      },
      "id": "msg_welcome",
      "name": "Telegram: Welcome",
      "type": "n8n-nodes-base.telegram",
      "typeVersion": 1.2,
      "position": [2000, 100],
      "credentials": {
        "telegramApi": {
          "id": "KGOR7voFnGIJfn1U",
          "name": "Telegram Bot AutoAgenda"
        }
      }
    },
    {
      "parameters": {
        "chatId": "={{ $json.chat_id }}",
        "text": "🤖 *Menú de Ayuda*\n\n🔹 /disponibilidad - Ver próximos horarios libres\n🔹 /misreservas - Consultar tus citas\n🔹 /ayuda - Mostrar este mensaje",
        "additionalFields": {
          "parse_mode": "Markdown"
        }
      },
      "id": "msg_help",
      "name": "Telegram: Help",
      "type": "n8n-nodes-base.telegram",
      "typeVersion": 1.2,
      "position": [2000, 260],
      "credentials": {
        "telegramApi": {
          "id": "KGOR7voFnGIJfn1U",
          "name": "Telegram Bot AutoAgenda"
        }
      }
    },
    {
      "parameters": {
        "jsCode": js_prep_avail
      },
      "id": "prep_avail",
      "name": "Code: Prep Availability",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [2000, 420]
    },
    {
      "parameters": {
        "workflowId": "c7Xlz-N2aAA2YENP5nGQg",
        "workflowInputs": {
          "mappingMode": "defineBelow",
          "value": {
            "professional_id": "={{ $json.professional_id }}",
            "telegram_id": "={{ $json.telegram_id }}",
            "start_date": "={{ $json.start_date }}",
            "end_date": "={{ $json.end_date }}"
          }
        }
      },
      "id": "exec_avail",
      "name": "Exec: Availability Engine",
      "type": "n8n-nodes-base.executeWorkflow",
      "typeVersion": 1.1,
      "position": [2220, 420]
    },
    {
      "parameters": {
        "jsCode": js_format_buttons
      },
      "id": "fmt_buttons",
      "name": "Code: Format Buttons",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [2440, 420]
    },
    {
      "parameters": {
        "chatId": "={{ $json.chat_id }}",
        "text": "={{ $json.text }}",
        "replyMarkup": "={{ $json.reply_markup }}",
        "additionalFields": {
          "parse_mode": "Markdown"
        }
      },
      "id": "send_buttons",
      "name": "Telegram: Send Slots",
      "type": "n8n-nodes-base.telegram",
      "typeVersion": 1.2,
      "position": [2660, 420],
      "credentials": {
        "telegramApi": {
          "id": "KGOR7voFnGIJfn1U",
          "name": "Telegram Bot AutoAgenda"
        }
      }
    },
    {
      "parameters": {
        "jsCode": js_process_callback
      },
      "id": "proc_callback",
      "name": "Code: Process Callback",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [1540, 560]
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
              "id": "is_book",
              "leftValue": "={{ $json.action }}",
              "rightValue": "book",
              "operator": {
                "type": "string",
                "operation": "equals"
              }
            }
          ],
          "combinator": "and"
        }
      },
      "id": "check_action",
      "name": "If: Action is Book?",
      "type": "n8n-nodes-base.if",
      "typeVersion": 2,
      "position": [1760, 560]
    },
    {
      "parameters": {
        "workflowId": "ZjW2rAm1rMJoBLZfzKqb2",
        "workflowInputs": {
          "mappingMode": "defineBelow",
          "value": {
            "user_id": "={{ $json.user_id }}",
            "professional_id": "={{ $json.professional_id }}",
            "service_id": "={{ $json.service_id }}",
            "start_time": "={{ $json.start_time }}",
            "end_time": "={{ $json.end_time }}"
          }
        }
      },
      "id": "exec_booking",
      "name": "Exec: Booking Transaction",
      "type": "n8n-nodes-base.executeWorkflow",
      "typeVersion": 1.1,
      "position": [2000, 560]
    },
    {
      "parameters": {
        "jsCode": js_format_response
      },
      "id": "fmt_booking",
      "name": "Code: Format Response",
      "type": "n8n-nodes-base.code",
      "typeVersion": 2,
      "position": [2220, 560]
    },
    {
      "parameters": {
        "chatId": "={{ $json.chat_id }}",
        "text": "={{ $json.text }}",
        "additionalFields": {
          "parse_mode": "Markdown"
        }
      },
      "id": "send_confirm",
      "name": "Telegram: Send Confirmation",
      "type": "n8n-nodes-base.telegram",
      "typeVersion": 1.2,
      "position": [2440, 560],
      "credentials": {
        "telegramApi": {
          "id": "KGOR7voFnGIJfn1U",
          "name": "Telegram Bot AutoAgenda"
        }
      }
    },
    {
      "parameters": {
        "chatId": "={{ $json.telegram_id }}",
        "text": "⛔ *Acceso Bloqueado*\n\nTu cuenta no tiene permisos o ha sido restringida.",
        "additionalFields": {
          "parse_mode": "Markdown"
        }
      },
      "id": "msg_block",
      "name": "Telegram: Blocked",
      "type": "n8n-nodes-base.telegram",
      "typeVersion": 1.2,
      "position": [1100, 600],
      "credentials": {
        "telegramApi": {
          "id": "KGOR7voFnGIJfn1U",
          "name": "Telegram Bot AutoAgenda"
        }
      }
    }
  ],
  "connections": {
    "Telegram Webhook": {
      "main": [[{"node": "Code: Normalize Input", "type": "main", "index": 0}]]
    },
    "Code: Normalize Input": {
      "main": [[{"node": "Exec: Security Firewall", "type": "main", "index": 0}]]
    },
    "Exec: Security Firewall": {
      "main": [[{"node": "If: Security Passed?", "type": "main", "index": 0}]]
    },
    "If: Security Passed?": {
      "main": [
        [{"node": "Code: Merge Context", "type": "main", "index": 0}],
        [{"node": "Telegram: Blocked", "type": "main", "index": 0}]
      ]
    },
    "Code: Merge Context": {
      "main": [[{"node": "Switch: Type", "type": "main", "index": 0}]]
    },
    "Switch: Type": {
      "main": [
        [{"node": "Code: Parse Command", "type": "main", "index": 0}],
        [{"node": "Code: Process Callback", "type": "main", "index": 0}]
      ]
    },
    "Code: Parse Command": {
      "main": [[{"node": "Switch: Command", "type": "main", "index": 0}]]
    },
    "Switch: Command": {
      "main": [
        [{"node": "Telegram: Welcome", "type": "main", "index": 0}],
        [{"node": "Telegram: Help", "type": "main", "index": 0}],
        [{"node": "Code: Prep Availability", "type": "main", "index": 0}]
      ]
    },
    "Code: Prep Availability": {
      "main": [[{"node": "Exec: Availability Engine", "type": "main", "index": 0}]]
    },
    "Exec: Availability Engine": {
      "main": [[{"node": "Code: Format Buttons", "type": "main", "index": 0}]]
    },
    "Code: Format Buttons": {
      "main": [[{"node": "Telegram: Send Slots", "type": "main", "index": 0}]]
    },
    "Code: Process Callback": {
      "main": [[{"node": "If: Action is Book?", "type": "main", "index": 0}]]
    },
    "If: Action is Book?": {
      "main": [
        [{"node": "Exec: Booking Transaction", "type": "main", "index": 0}]
      ]
    },
    "Exec: Booking Transaction": {
      "main": [[{"node": "Code: Format Response", "type": "main", "index": 0}]]
    },
    "Code: Format Response": {
      "main": [[{"node": "Telegram: Send Confirmation", "type": "main", "index": 0}]]
    }
  },
  "settings": {
    "executionOrder": "v1"
  }
}

with open('workflows/01_Telegram_Gateway.json', 'w') as f:
    json.dump(workflow, f, indent=2)