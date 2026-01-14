#!/usr/bin/env python3
"""
Defensive Programming Phase 2 Implementation
Edge Cases and Null Safety
"""

import json
import sys

def add_null_safety_to_availability(workflow_path):
    """Add null safety and edge case handling to Availability Engine"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Calculate Available Slots':
            # Add comprehensive null safety
            new_code = """// ============================================================================
// EDGE CASE HANDLING & NULL SAFETY
// ============================================================================

// Safe array access
function safeArray(value) {
    if (Array.isArray(value)) return value;
    if (value === null || value === undefined) return [];
    return [value];
}

// Safe property access
function safeGet(obj, path, defaultValue = null) {
    if (!obj || typeof obj !== 'object') return defaultValue;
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

// ============================================================================
// MAIN LOGIC WITH DEFENSIVE PATTERNS
// ============================================================================

const { DateTime } = require('luxon');

// Validate Luxon availability (EDGE CASE: Library not loaded)
if (typeof DateTime === 'undefined') {
    return [{
        json: {
            error: 'LUXON_NOT_AVAILABLE',
            message: 'Error del servidor. Por favor, contacta al administrador.',
            status: 500,
            timestamp: new Date().toISOString()
        }
    }];
}

// Get inputs with null safety
const professionalData = $('Postgres: Get Professional Config').first()?.json;
const schedules = safeArray($('Postgres: Get Schedules').all());
const gcalBusy = safeArray($('Google Calendar: Get Busy Times').all());
const dbAppointments = safeArray($('Postgres: Get Existing Appointments').all());

// EDGE CASE: No professional data
if (!professionalData || !professionalData.id) {
    return [{
        json: {
            error: 'PROFESSIONAL_NOT_FOUND',
            message: 'Profesional no encontrado.',
            slots: [],
            timestamp: new Date().toISOString()
        }
    }];
}

// EDGE CASE: No schedules configured
if (schedules.length === 0) {
    return [{
        json: {
            error: 'NO_SCHEDULE_CONFIGURED',
            message: 'El profesional no tiene horarios configurados.',
            slots: [],
            timestamp: new Date().toISOString()
        }
    }];
}

// Get timezone with default
const timezone = safeGet(professionalData, 'timezone', 'America/Santiago');
const slotDuration = safeGet(professionalData, 'slot_duration_minutes', 30);

// EDGE CASE: Invalid slot duration
if (slotDuration < 15 || slotDuration > 240) {
    console.warn(`Invalid slot_duration: ${slotDuration}, using default 30`);
    slotDuration = 30;
}

// Get date range
const startDate = $json.start_date;
const endDate = $json.end_date;

// Parse dates with error handling
let currentDate;
try {
    currentDate = DateTime.fromISO(startDate, { zone: timezone });
    if (!currentDate.isValid) {
        throw new Error(`Invalid start_date: ${currentDate.invalidReason}`);
    }
} catch (error) {
    return [{
        json: {
            error: 'INVALID_DATE',
            message: error.message,
            slots: [],
            timestamp: new Date().toISOString()
        }
    }];
}

const endDateTime = DateTime.fromISO(endDate, { zone: timezone });
const now = DateTime.now().setZone(timezone);
const minNoticeHours = safeGet(professionalData, 'min_notice_hours', 2);

// Collect busy times with null safety
const busyTimes = [];

// Add GCal busy times (EDGE CASE: GCal might be empty or error)
gcalBusy.forEach(event => {
    const start = safeGet(event, 'json.start', null);
    const end = safeGet(event, 'json.end', null);
    if (start && end) {
        busyTimes.push({
            start: DateTime.fromISO(start, { zone: timezone }),
            end: DateTime.fromISO(end, { zone: timezone })
        });
    }
});

// Add DB appointments (EDGE CASE: DB might be empty)
dbAppointments.forEach(apt => {
    const start = safeGet(apt, 'json.start_time', null);
    const end = safeGet(apt, 'json.end_time', null);
    if (start && end) {
        busyTimes.push({
            start: DateTime.fromISO(start, { zone: timezone }),
            end: DateTime.fromISO(end, { zone: timezone })
        });
    }
});

// Generate slots
const availableSlots = [];
let iterationCount = 0;
const MAX_ITERATIONS = 1000; // EDGE CASE: Prevent infinite loops

while (currentDate <= endDateTime && iterationCount < MAX_ITERATIONS) {
    iterationCount++;
    
    const dayOfWeek = currentDate.weekday; // 1=Monday, 7=Sunday
    
    // Find schedule for this day (EDGE CASE: No schedule for this day)
    const daySchedule = schedules.find(s => {
        const schedDay = safeGet(s, 'json.day_of_week', -1);
        return schedDay === dayOfWeek;
    });
    
    if (daySchedule) {
        const scheduleStart = safeGet(daySchedule, 'json.start_time', '09:00');
        const scheduleEnd = safeGet(daySchedule, 'json.end_time', '18:00');
        
        // Parse times with error handling
        let slotStart, slotEnd;
        try {
            const [startHour, startMin] = scheduleStart.split(':').map(Number);
            const [endHour, endMin] = scheduleEnd.split(':').map(Number);
            
            // EDGE CASE: Invalid time format
            if (isNaN(startHour) || isNaN(startMin) || isNaN(endHour) || isNaN(endMin)) {
                console.warn(`Invalid time format for day ${dayOfWeek}: ${scheduleStart}-${scheduleEnd}`);
                currentDate = currentDate.plus({ days: 1 }).startOf('day');
                continue;
            }
            
            slotStart = currentDate.set({ hour: startHour, minute: startMin, second: 0 });
            slotEnd = currentDate.set({ hour: endHour, minute: endMin, second: 0 });
        } catch (error) {
            console.error(`Error parsing schedule times: ${error.message}`);
            currentDate = currentDate.plus({ days: 1 }).startOf('day');
            continue;
        }
        
        // Generate slots for this day
        while (slotStart < slotEnd) {
            const slotEndTime = slotStart.plus({ minutes: slotDuration });
            
            // EDGE CASE: Slot extends beyond schedule end
            if (slotEndTime > slotEnd) {
                break;
            }
            
            // Check if slot is in the future with min notice
            const minNoticeTime = now.plus({ hours: minNoticeHours });
            if (slotStart < minNoticeTime) {
                slotStart = slotStart.plus({ minutes: slotDuration });
                continue;
            }
            
            // EDGE CASE: Check for DST transitions
            if (!slotStart.isValid || !slotEndTime.isValid) {
                console.warn(`Invalid datetime during DST transition: ${slotStart.toISO()}`);
                slotStart = slotStart.plus({ minutes: slotDuration });
                continue;
            }
            
            // Check for conflicts (EDGE CASE: Empty busy times)
            const hasConflict = busyTimes.some(busy => {
                // Null safety on busy times
                if (!busy || !busy.start || !busy.end) return false;
                return slotStart < busy.end && slotEndTime > busy.start;
            });
            
            if (!hasConflict) {
                availableSlots.push({
                    start_time: slotStart.toISO(),
                    end_time: slotEndTime.toISO(),
                    duration_minutes: slotDuration,
                    date: slotStart.toISODate(),
                    time: slotStart.toFormat('HH:mm')
                });
            }
            
            slotStart = slotStart.plus({ minutes: slotDuration });
        }
    }
    
    currentDate = currentDate.plus({ days: 1 }).startOf('day');
}

// EDGE CASE: Iteration limit reached
if (iterationCount >= MAX_ITERATIONS) {
    console.warn('Maximum iteration limit reached in slot generation');
}

// EDGE CASE: No slots available
if (availableSlots.length === 0) {
    return [{
        json: {
            status: 'NO_SLOTS_AVAILABLE',
            message: 'No hay horarios disponibles en el rango solicitado.',
            slots: [],
            professional_id: professionalData.id,
            date_range: { start: startDate, end: endDate },
            timestamp: new Date().toISOString()
        }
    }];
}

// Limit slots to prevent overwhelming response (EDGE CASE: Too many slots)
const MAX_SLOTS = 100;
const limitedSlots = availableSlots.slice(0, MAX_SLOTS);

if (availableSlots.length > MAX_SLOTS) {
    console.warn(`Truncated ${availableSlots.length} slots to ${MAX_SLOTS}`);
}

return [{
    json: {
        status: 'SUCCESS',
        slots: limitedSlots,
        total_slots: limitedSlots.length,
        professional_id: professionalData.id,
        date_range: { start: startDate, end: endDate },
        truncated: availableSlots.length > MAX_SLOTS,
        timestamp: new Date().toISOString()
    }
}];
"""
            
            node['parameters']['jsCode'] = new_code
            print("✅ Added comprehensive edge case handling to 'Code: Calculate Available Slots'")
            break
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

def add_null_safety_to_booking(workflow_path):
    """Add null safety to Booking Transaction"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Process GCal Response':
            new_code = """// ============================================================================
// NULL SAFETY FOR GCAL RESPONSE
// ============================================================================

function safeGet(obj, path, defaultValue = null) {
    if (!obj || typeof obj !== 'object') return defaultValue;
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

// Get GCal response with null safety
const gcalResponse = $('Google Calendar: Create Event').first()?.json;

// EDGE CASE: No GCal response
if (!gcalResponse) {
    return [{
        json: {
            error: 'GCAL_NO_RESPONSE',
            message: 'No se recibió respuesta de Google Calendar',
            timestamp: new Date().toISOString()
        }
    }];
}

// EDGE CASE: GCal returned error
const gcalError = safeGet(gcalResponse, 'error', null);
if (gcalError) {
    return [{
        json: {
            error: 'CALENDAR_SYNC_ERROR',
            message: 'No se pudo sincronizar con el calendario',
            details: gcalError,
            timestamp: new Date().toISOString()
        }
    }];
}

// Extract event ID with null safety
const eventId = safeGet(gcalResponse, 'id', null) || safeGet(gcalResponse, 'eventId', null);

// EDGE CASE: No event ID returned
if (!eventId) {
    console.warn('GCal event created but no ID returned');
}

// Get booking data
const bookingData = $('Postgres: Create Booking').first()?.json;

// EDGE CASE: No booking data
if (!bookingData || !bookingData.id) {
    return [{
        json: {
            error: 'BOOKING_NOT_FOUND',
            message: 'Error al crear la reserva',
            timestamp: new Date().toISOString()
        }
    }];
}

return [{
    json: {
        status: 'SUCCESS',
        booking_id: bookingData.id,
        google_event_id: eventId,
        start_time: safeGet(bookingData, 'start_time', null),
        end_time: safeGet(bookingData, 'end_time', null),
        professional_id: safeGet(bookingData, 'professional_id', null),
        timestamp: new Date().toISOString()
    }
}];
"""
            
            node['parameters']['jsCode'] = new_code
            print("✅ Added null safety to 'Code: Process GCal Response'")
            break
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

def add_array_safety_to_gateway(workflow_path):
    """Add array safety patterns to Gateway"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    for node in workflow['nodes']:
        if node.get('name') == 'Code: Process Callback':
            current_code = node['parameters']['jsCode']
            
            # Add array safety wrapper
            new_code = """// ============================================================================
// ARRAY SAFETY PATTERNS
// ============================================================================

function safeFirst(array, defaultValue = null) {
    if (!Array.isArray(array) || array.length === 0) {
        return defaultValue;
    }
    return array[0];
}

function safeGet(obj, path, defaultValue = null) {
    if (!obj || typeof obj !== 'object') return defaultValue;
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

// ============================================================================
// CALLBACK PROCESSING WITH NULL SAFETY
// ============================================================================

const context = $input.first()?.json;

// EDGE CASE: No context
if (!context) {
    return [{
        json: {
            action: 'error',
            error: 'NO_CONTEXT',
            message: 'No se recibió contexto de callback'
        }
    }];
}

// Get user data with null safety
const userResult = $('Postgres: Get User ID').all();
const user = safeFirst(userResult)?.json;

// EDGE CASE: User not found
if (!user || !user.id) {
    return [{
        json: {
            action: 'error',
            error: 'USER_NOT_FOUND',
            message: 'Usuario no encontrado',
            chat_id: safeGet(context, 'chat_id', 0)
        }
    }];
}

const data = safeGet(context, 'action_data', '');
const parts = data.split('|');

// EDGE CASE: Invalid callback data format
if (parts[0] === 'book' && parts.length === 3) {
    return [{
        json: {
            action: 'book',
            user_id: user.id,
            professional_id: safeGet(user, 'professional_id', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4'),
            service_id: '0833b301-4b02-44f4-92a4-f862575f5f6c',
            start_time: parts[1],
            end_time: parts[2],
            chat_id: safeGet(context, 'chat_id', 0),
            telegram_id: safeGet(context, 'telegram_id', 0)
        }
    }];
}

// EDGE CASE: Unknown action
return [{
    json: {
        action: 'unknown',
        error: 'INVALID_CALLBACK_FORMAT',
        message: 'Formato de callback inválido',
        chat_id: safeGet(context, 'chat_id', 0),
        received_data: data
    }
}];
"""
            
            node['parameters']['jsCode'] = new_code
            print("✅ Added array safety to 'Code: Process Callback'")
            break
    
    with open(workflow_path, 'w', encoding='utf-8') as f:
        json.dump(workflow, f, indent=2, ensure_ascii=False)
    print(f"✅ Updated {workflow_path}")
    return True

if __name__ == '__main__':
    print("🚀 Defensive Programming - Phase 2 Implementation\n")
    
    print("📌 Adding edge case handling to Availability Engine")
    add_null_safety_to_availability('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json')
    print()
    
    print("📌 Adding null safety to Booking Transaction")
    add_null_safety_to_booking('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/04_Booking_Transaction.json')
    print()
    
    print("📌 Adding array safety to Gateway")
    add_array_safety_to_gateway('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json')
    print()
    
    print("✅ Phase 2 Implementation Complete!")
    print("\n📋 Summary:")
    print("- Null safety patterns added")
    print("- Array safety with safe accessors")
    print("- Edge cases handled:")
    print("  • Empty arrays")
    print("  • Null/undefined values")
    print("  • Invalid data formats")
    print("  • DST transitions")
    print("  • Infinite loop prevention")
    print("  • Response size limits")
    print("\n🧪 Next: Validate JSON syntax")
