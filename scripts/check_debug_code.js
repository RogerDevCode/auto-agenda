/**
 * Defensive Programming Utilities
 * Comprehensive validation and safety functions for n8n workflows
 */

// ============================================================================
// TYPE VALIDATION
// ============================================================================

function validateTelegramId(raw) {
    if (raw === null || raw === undefined) {
        throw new Error('telegram_id is required');
    }
    
    const id = typeof raw === 'string' ? parseInt(raw, 10) : raw;
    
    if (!Number.isInteger(id) || id <= 0 || id > 9999999999) {
        throw new Error(`Invalid telegram_id: ${raw}`);
    }
    
    return id;
}

function validateUUID(value, fieldName = 'UUID') {
    const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
    
    if (!value) {
        throw new Error(`${fieldName} is required`);
    }
    
    if (typeof value !== 'string' || !uuidRegex.test(value)) {
        throw new Error(`${fieldName} must be a valid UUID v4. Got: ${value}`);
    }
    
    return value;
}

function validateEnum(value, allowedValues, fieldName = 'value') {
    if (!allowedValues.includes(value)) {
        throw new Error(
            `${fieldName} must be one of: ${allowedValues.join(', ')}. Got: ${value}`
        );
    }
    return value;
}

// ============================================================================
// RANGE VALIDATION
// ============================================================================

function validateDateRange(start, end, options = {}) {
    const {
        allowPast = false,
        maxRangeDays = 90,
        timezone = 'America/Santiago'
    } = options;
    
    const now = new Date();
    const startDate = new Date(start);
    const endDate = new Date(end);
    
    // Validar formato
    if (isNaN(startDate.getTime())) {
        throw new Error(`Invalid start_date format: ${start}`);
    }
    
    if (isNaN(endDate.getTime())) {
        throw new Error(`Invalid end_date format: ${end}`);
    }
    
    // Validar fechas pasadas
    if (!allowPast && startDate < now) {
        throw new Error('start_date cannot be in the past');
    }
    
    // Validar orden
    if (startDate >= endDate) {
        throw new Error('start_date must be before end_date');
    }
    
    // Validar rango máximo
    const rangeDays = (endDate - startDate) / (1000 * 60 * 60 * 24);
    if (rangeDays > maxRangeDays) {
        throw new Error(`Date range cannot exceed ${maxRangeDays} days. Got: ${rangeDays.toFixed(1)} days`);
    }
    
    return { startDate, endDate, rangeDays };
}

function validateNumericRange(value, min, max, fieldName = 'value') {
    const num = typeof value === 'string' ? parseFloat(value) : value;
    
    if (isNaN(num)) {
        throw new Error(`${fieldName} must be a number. Got: ${value}`);
    }
    
    if (num < min || num > max) {
        throw new Error(`${fieldName} must be between ${min} and ${max}. Got: ${num}`);
    }
    
    return num;
}

// ============================================================================
// STRING SANITIZATION
// ============================================================================

function sanitizeString(input, maxLength = 255) {
    if (input === null || input === undefined) {
        return '';
    }
    
    if (typeof input !== 'string') {
        input = String(input);
    }
    
    return input
        .trim()
        .substring(0, maxLength)
        .replace(/[<>\"'`]/g, '')  // XSS prevention
        .replace(/[\x00-\x1F\x7F]/g, '')  // Control characters
        .replace(/[\u0000-\u001F\u007F-\u009F]/g, '');  // Unicode control chars
}

function sanitizeRUT(rut) {
    if (!rut) return null;
    
    // Remove all non-alphanumeric except hyphen
    return String(rut)
        .toUpperCase()
        .replace(/[^0-9K-]/g, '')
        .substring(0, 12);  // Max length for Chilean RUT
}

// ============================================================================
// NULL SAFETY
// ============================================================================

function safeGet(obj, path, defaultValue = null) {
    if (!obj || typeof obj !== 'object') {
        return defaultValue;
    }
    
    const keys = path.split('.');
    let result = obj;
    
    for (const key of keys) {
        if (result === null || result === undefined || typeof result !== 'object') {
            return defaultValue;
        }
        result = result[key];
    }
    
    return result !== undefined ? result : defaultValue;
}

function ensureArray(value) {
    if (Array.isArray(value)) {
        return value;
    }
    
    if (value === null || value === undefined) {
        return [];
    }
    
    return [value];
}

function firstOrDefault(array, defaultValue = null) {
    if (!Array.isArray(array) || array.length === 0) {
        return defaultValue;
    }
    return array[0];
}

// ============================================================================
// SCHEMA VALIDATION
// ============================================================================

function validateAgainstSchema(data, schema) {
    const errors = [];
    const validated = {};
    
    for (const [field, rules] of Object.entries(schema)) {
        const value = data[field];
        
        // Check required
        if (rules.required && (value === null || value === undefined || value === '')) {
            errors.push(`${field} is required`);
            continue;
        }
        
        // Skip validation if not required and empty
        if (!rules.required && (value === null || value === undefined || value === '')) {
            validated[field] = rules.default !== undefined ? rules.default : null;
            continue;
        }
        
        // Type validation
        if (rules.type) {
            try {
                switch (rules.type) {
                    case 'uuid':
                        validated[field] = validateUUID(value, field);
                        break;
                    case 'integer':
                        validated[field] = validateNumericRange(
                            value,
                            rules.min ?? -Infinity,
                            rules.max ?? Infinity,
                            field
                        );
                        break;
                    case 'string':
                        validated[field] = sanitizeString(value, rules.maxLength ?? 255);
                        break;
                    case 'datetime':
                        const date = new Date(value);
                        if (isNaN(date.getTime())) {
                            throw new Error(`Invalid datetime format`);
                        }
                        validated[field] = date.toISOString();
                        break;
                    case 'enum':
                        validated[field] = validateEnum(value, rules.values, field);
                        break;
                    default:
                        validated[field] = value;
                }
            } catch (error) {
                errors.push(`${field}: ${error.message}`);
                continue;
            }
        }
        
        // Custom validation
        if (rules.validate && typeof rules.validate === 'function') {
            try {
                if (!rules.validate(validated[field], validated)) {
                    errors.push(`${field} failed custom validation`);
                }
            } catch (error) {
                errors.push(`${field}: ${error.message}`);
            }
        }
    }
    
    if (errors.length > 0) {
        return {
            valid: false,
            errors: errors,
            data: null
        };
    }
    
    return {
        valid: true,
        errors: [],
        data: validated
    };
}

// ============================================================================
// ERROR HANDLING
// ============================================================================

function safeExecute(fn, context = 'Unknown', options = {}) {
    const { logErrors = true, rethrow = false } = options;
    
    try {
        const result = fn();
        return {
            success: true,
            data: result,
            error: null
        };
    } catch (error) {
        if (logErrors) {
            console.error(`[${context}] Error:`, error.message);
            console.error('Stack:', error.stack);
        }
        
        const errorResponse = {
            success: false,
            data: null,
            error: {
                code: 'EXECUTION_ERROR',
                message: error.message,
                context: context,
                timestamp: new Date().toISOString()
            }
        };
        
        if (rethrow) {
            throw error;
        }
        
        return errorResponse;
    }
}

// ============================================================================
// LOGGING
// ============================================================================

function logValidationError(field, value, error, metadata = {}) {
    const logEntry = {
        type: 'VALIDATION_ERROR',
        field: field,
        value: String(value).substring(0, 100),  // Truncate for safety
        error: error,
        metadata: metadata,
        timestamp: new Date().toISOString()
    };
    
    console.error('[VALIDATION]', JSON.stringify(logEntry));
    
    return logEntry;
}

// ============================================================================
// EXPORTS (for n8n Code nodes)
// ============================================================================

// Usage in n8n:
// Copy this entire file content into a Code node
// Then call functions like:
// const telegramId = validateTelegramId($json.telegram_id);
// const uuid = validateUUID($json.user_id, 'user_id');
// const sanitized = sanitizeString($json.text_content);


// ============================================================================
// AVAILABILITY REQUEST SCHEMA
// ============================================================================

const rawInput = $input.all()[0].json || {};
const inputData = rawInput.body || rawInput;

const schema = {
    professional_id: {
        type: 'uuid',
        required: true
    },
    telegram_id: {
        type: 'integer',
        required: true,
        min: 1,
        max: 9999999999
    },
    start_date: {
        type: 'string',
        required: true,
        validate: (v) => /^\d{4}-\d{2}-\d{2}$/.test(v)
    },
    end_date: {
        type: 'string',
        required: true,
        validate: (v) => /^\d{4}-\d{2}-\d{2}$/.test(v)
    },
    timezone: {
        type: 'string',
        required: false,
        default: 'America/Santiago'
    }
};


const validation = validateAgainstSchema(inputData, schema);
return [{
    json: {
        status: 'DEBUG_FORCED',
        input_seen: inputData,
        raw_input: rawInput,
        validation_result: validation
    }
}];


if (!validation.valid) {
    return [{
        json: {
            error: 'VALIDATION_FAILED',
            message: 'Input validation failed',
            details: validation.errors,
            timestamp: new Date().toISOString()
        }
    }];
}

// Additional date range validation
try {
    validateDateRange(
        validation.data.start_date,
        validation.data.end_date,
        { allowPast: false, maxRangeDays: 90 }
    );
} catch (error) {
    return [{
        json: {
            error: 'INVALID_DATE_RANGE',
            message: error.message,
            timestamp: new Date().toISOString()
        }
    }];
}

return [{ json: validation.data }];
// DEBUG: ECHO INPUT
return [{
    json: {
        status: 'DEBUG',
        input_seen: inputData,
        raw_input: rawInput,
        validation_valid: validation.valid,
        validation_errors: validation.errors
    }
}];

