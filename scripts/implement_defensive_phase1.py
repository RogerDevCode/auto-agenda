#!/usr/bin/env python3
"""
Defensive Programming Phase 1 Implementation
Adds comprehensive input validation to all workflows
"""

import json
import sys

# Read validation utilities
with open('/home/manager/Sync/N8N Projects/AutoAgenda/scripts/validation_utils.js', 'r', encoding='utf-8') as f:
    VALIDATION_UTILS = f.read()

def add_validation_to_gateway(workflow_path):
    """Add comprehensive validation to Gateway workflow"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    # Find "Code: Normalize Input" node
    for i, node in enumerate(workflow['nodes']):
        if node.get('name') == 'Code: Normalize Input':
            # Update code to include validation
            current_code = node['parameters']['jsCode']
            
            # Prepend validation utilities
            new_code = f"""{VALIDATION_UTILS}

// ============================================================================
// GATEWAY INPUT VALIDATION
// ============================================================================

{current_code}

// Validate normalized output
const validation = safeExecute(() => {{
    validateTelegramId(telegram_id);
    
    if (type === 'unknown') {{
        throw new Error('Could not determine message type');
    }}
    
    return true;
}}, 'Gateway Input Validation');

if (!validation.success) {{
    return [{{
        json: {{
            error: 'INVALID_INPUT',
            message: validation.error.message,
            telegram_id: '0',
            type: 'error'
        }}
    }}];
}}
"""
            
            node['parameters']['jsCode'] = new_code
            print("✅ Added validation utilities to 'Code: Normalize Input'")
            break
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

def add_validation_to_availability(workflow_path):
    """Add schema validation to Availability Engine"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Validate & Sanitize Input':
            # Enhanced validation with schema
            new_code = f"""{VALIDATION_UTILS}

// ============================================================================
// AVAILABILITY REQUEST SCHEMA
// ============================================================================

const inputData = $input.all()[0].json || {{}};

const schema = {{
    professional_id: {{
        type: 'uuid',
        required: true
    }},
    telegram_id: {{
        type: 'integer',
        required: true,
        min: 1,
        max: 9999999999
    }},
    start_date: {{
        type: 'string',
        required: true,
        validate: (v) => /^\\d{{4}}-\\d{{2}}-\\d{{2}}$/.test(v)
    }},
    end_date: {{
        type: 'string',
        required: true,
        validate: (v) => /^\\d{{4}}-\\d{{2}}-\\d{{2}}$/.test(v)
    }},
    timezone: {{
        type: 'string',
        required: false,
        default: 'America/Santiago'
    }}
}};

const validation = validateAgainstSchema(inputData, schema);

if (!validation.valid) {{
    return [{{
        json: {{
            error: 'VALIDATION_FAILED',
            message: 'Input validation failed',
            details: validation.errors,
            timestamp: new Date().toISOString()
        }}
    }}];
}}

// Additional date range validation
try {{
    validateDateRange(
        validation.data.start_date,
        validation.data.end_date,
        {{ allowPast: false, maxRangeDays: 90 }}
    );
}} catch (error) {{
    return [{{
        json: {{
            error: 'INVALID_DATE_RANGE',
            message: error.message,
            timestamp: new Date().toISOString()
        }}
    }}];
}}

return [{{ json: validation.data }}];
"""
            
            node['parameters']['jsCode'] = new_code
            print("✅ Added schema validation to 'Code: Validate & Sanitize Input'")
            break
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

def add_validation_to_booking(workflow_path):
    """Add comprehensive validation to Booking Transaction"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Validate Input':
            new_code = f"""{VALIDATION_UTILS}

// ============================================================================
// BOOKING REQUEST SCHEMA
// ============================================================================

const inputData = $input.all()[0].json || {{}};

const schema = {{
    user_id: {{
        type: 'uuid',
        required: true
    }},
    professional_id: {{
        type: 'uuid',
        required: true
    }},
    service_id: {{
        type: 'uuid',
        required: true
    }},
    start_time: {{
        type: 'datetime',
        required: true,
        validate: (v) => new Date(v) > new Date()  // Must be future
    }},
    end_time: {{
        type: 'datetime',
        required: true,
        validate: (v, data) => new Date(v) > new Date(data.start_time)  // Must be after start
    }},
    telegram_id: {{
        type: 'integer',
        required: false
    }}
}};

const validation = validateAgainstSchema(inputData, schema);

if (!validation.valid) {{
    return [{{
        json: {{
            error: 'VALIDATION_FAILED',
            message: 'Booking validation failed',
            details: validation.errors,
            timestamp: new Date().toISOString()
        }}
    }}];
}}

// Additional business rules
const startTime = new Date(validation.data.start_time);
const endTime = new Date(validation.data.end_time);
const duration = (endTime - startTime) / (1000 * 60);  // minutes

if (duration < 15) {{
    return [{{
        json: {{
            error: 'INVALID_DURATION',
            message: 'Booking duration must be at least 15 minutes',
            timestamp: new Date().toISOString()
        }}
    }}];
}}

if (duration > 480) {{  // 8 hours
    return [{{
        json: {{
            error: 'INVALID_DURATION',
            message: 'Booking duration cannot exceed 8 hours',
            timestamp: new Date().toISOString()
        }}
    }}];
}}

return [{{ json: validation.data }}];
"""
            
            node['parameters']['jsCode'] = new_code
            print("✅ Added schema validation to 'Code: Validate Input'")
            break
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

if __name__ == '__main__':
    print("🚀 Defensive Programming - Phase 1 Implementation\n")
    
    print("📌 Adding validation to Gateway")
    add_validation_to_gateway('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json')
    print()
    
    print("📌 Adding schema validation to Availability Engine")
    add_validation_to_availability('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json')
    print()
    
    print("📌 Adding schema validation to Booking Transaction")
    add_validation_to_booking('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/04_Booking_Transaction.json')
    print()
    
    print("✅ Phase 1 Implementation Complete!")
    print("\n📋 Summary:")
    print("- Validation utilities library created")
    print("- Gateway: Input validation with type checking")
    print("- Availability: Schema validation + date range checks")
    print("- Booking: Schema validation + business rules")
    print("\n🧪 Next: Validate JSON syntax")
