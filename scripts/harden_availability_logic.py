import json

FILE_PATH = "workflows/03_Availability_Engine.json"
NODE_ID = "calc-id"

# The NEW Hardened Code
NEW_CODE = r"""
const { DateTime } = require('luxon');

// --- Helper Functions ---
function safeGet(obj, path, defaultValue = null) {
    if (!obj || typeof obj !== 'object') return defaultValue;
    const keys = path.split('.');
    let result = obj;
    for (const key of keys) {
        if (result === null || result === undefined) return defaultValue;
        result = result[key];
    }
    return result !== undefined ? result : defaultValue;
}

function safeArray(arr) {
    if (Array.isArray(arr)) return arr;
    if (arr) return [arr];
    return [];
}

try {
    // --- Input Validation ---
    const configItem = $('Consolidate').first();
    if (!configItem) throw new Error('Missing configuration data');
    const config = configItem.json;

    const contextItem = $('Normalize').first();
    if (!contextItem) throw new Error('Missing context data');
    const context = contextItem.json;

    const timezone = safeGet(config, 'timezone', 'America/Santiago');
    const slotDuration = parseInt(safeGet(config, 'slot_duration_minutes', 30));
    const minNotice = parseInt(safeGet(config, 'min_notice_hours', 2));

    if (isNaN(slotDuration) || slotDuration <= 0) throw new Error('Invalid slot_duration_minutes');
    if (isNaN(minNotice) || minNotice < 0) throw new Error('Invalid min_notice_hours');

    if (!context.start_date || !context.end_date) throw new Error('Missing date range');

    const startDate = DateTime.fromISO(context.start_date, { zone: timezone }).startOf('day');
    const endDate = DateTime.fromISO(context.end_date, { zone: timezone }).endOf('day');
    const now = DateTime.now().setZone(timezone);

    if (!startDate.isValid || !endDate.isValid) throw new Error('Invalid date format');

    let busy = [];

    // --- Process DB Appointments ---
    safeArray($('DB Busy').all()).forEach(item => {
        try {
            const start = safeGet(item, 'json.start_time');
            const end = safeGet(item, 'json.end_time');
            if (start && end) {
                busy.push({
                    s: DateTime.fromISO(start).toMillis(),
                    e: DateTime.fromISO(end).toMillis()
                });
            }
        } catch (e) {
            console.warn('[WARN] Invalid DB appointment:', e.message);
        }
    });

    // --- Process GCal Events ---
    const gcalItem = $('GCal HTTP').first();
    const gcalItems = safeGet(gcalItem, 'json.items', []);
    
    safeArray(gcalItems).forEach(g => {
        try {
            if (g.status === 'cancelled') return;
            
            let s, e;
            const startDateTime = safeGet(g, 'start.dateTime');
            const endDateTime = safeGet(g, 'end.dateTime');
            const startDateVal = safeGet(g, 'start.date');
            const endDateVal = safeGet(g, 'end.date');

            if (startDateTime && endDateTime) {
                s = DateTime.fromISO(startDateTime).toMillis();
                e = DateTime.fromISO(endDateTime).toMillis();
            } else if (startDateVal && endDateVal) {
                s = DateTime.fromISO(startDateVal, { zone: timezone }).startOf('day').toMillis();
                e = DateTime.fromISO(endDateVal, { zone: timezone }).endOf('day').toMillis();
            }

            if (s && e) busy.push({ s, e });
        } catch (e) {
            console.warn('[WARN] Invalid GCal event:', e.message);
        }
    });

    // --- Slot Generation ---
    let slots = [];
    let current = startDate;
    const schedules = safeArray(config.schedules);

    // Safety Loop Limit
    let daysProcessed = 0;
    while (current <= endDate && daysProcessed < 365) {
        const day = current.weekday;
        // Filter rules for this day
        const rules = schedules.filter(s => {
            const d = safeGet(s, 'day_of_week');
            return d === day || d === (day % 7);
        });

        rules.forEach(r => {
            try {
                const startTimeStr = safeGet(r, 'start_time');
                const endTimeStr = safeGet(r, 'end_time');
                
                if (!startTimeStr || !endTimeStr) return;

                let sTime = current.set({ 
                    hour: parseInt(startTimeStr.split(':')[0]), 
                    minute: parseInt(startTimeStr.split(':')[1]) 
                });
                let eTime = current.set({ 
                    hour: parseInt(endTimeStr.split(':')[0]), 
                    minute: parseInt(endTimeStr.split(':')[1]) 
                });

                if (!sTime.isValid || !eTime.isValid) return;

                // Loop slots
                let slotCount = 0;
                while (sTime.plus({ minutes: slotDuration }) <= eTime && slotCount < 100) {
                    const slotEnd = sTime.plus({ minutes: slotDuration });
                    const sMs = sTime.toMillis();
                    const eMs = slotEnd.toMillis();

                    // Rules: Not past + No conflict
                    const isPast = sTime <= now.plus({ hours: minNotice });
                    const hasConflict = busy.some(b => sMs < b.e && eMs > b.s);

                    if (!isPast && !hasConflict) {
                        slots.push({
                            time: sTime.toFormat('HH:mm'),
                            date: sTime.toISODate(),
                            start: sTime.toISO()
                        });
                    }
                    sTime = slotEnd;
                    slotCount++;
                }
            } catch (e) {
                console.warn('[WARN] Error processing rule:', e.message);
            }
        });
        
        current = current.plus({ days: 1 });
        daysProcessed++;
    }

    return [{
        json: {
            status: 'SUCCESS',
            slots: slots,
            count: slots.length,
            debug_busy: busy.length
        }
    }];

} catch (error) {
    return [{
        json: {
            status: 'ERROR',
            error_code: 'CALCULATION_FAILED',
            message: 'Error calculating slots',
            details: error.message,
            timestamp: new Date().toISOString()
        }
    }];
}
"""

try:
    with open(FILE_PATH, 'r') as f:
        data = json.load(f)

    for node in data['nodes']:
        if node['id'] == NODE_ID:
            node['parameters']['jsCode'] = NEW_CODE
            print("✅ Hardened Logic Injected.")
            break
            
    with open(FILE_PATH, 'w') as f_out:
        json.dump(data, f_out, indent=2)

except Exception as e:
    print(f"❌ Error: {e}")
