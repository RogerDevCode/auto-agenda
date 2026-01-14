-- ============================================================================
-- MED-05: Soft Delete for Appointments
-- ============================================================================
-- Purpose: Preserve appointment data for analytics instead of hard delete
-- ============================================================================

-- 1. Add cancellation columns
ALTER TABLE appointments 
ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS cancelled_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS cancellation_reason TEXT,
ADD COLUMN IF NOT EXISTS cancelled_by UUID REFERENCES users(id);

-- 2. Create index for active appointments (excludes cancelled)
CREATE INDEX IF NOT EXISTS idx_appointments_active 
ON appointments(professional_id, start_time) 
WHERE deleted_at IS NULL AND cancelled_at IS NULL AND status != 'cancelled';

-- 3. Update conflict check to exclude cancelled appointments
-- This query should be used in WF04 "Postgres: Check Conflicts"
-- 
-- SELECT COUNT(*) as conflict_count 
-- FROM appointments 
-- WHERE professional_id = $1::uuid 
--   AND status IN ('confirmed', 'pending')
--   AND cancelled_at IS NULL
--   AND deleted_at IS NULL
--   AND ((start_time < $3::timestamptz AND end_time > $2::timestamptz))
-- FOR UPDATE;

-- 4. Function to soft delete (cancel) appointment
CREATE OR REPLACE FUNCTION cancel_appointment(
    p_appointment_id UUID,
    p_user_id UUID,
    p_reason TEXT DEFAULT 'User cancellation'
)
RETURNS TABLE(
    success BOOLEAN,
    message TEXT,
    appointment_data JSONB
) AS $$
DECLARE
    v_appointment RECORD;
BEGIN
    -- Get appointment details
    SELECT * INTO v_appointment
    FROM appointments
    WHERE id = p_appointment_id
      AND user_id = p_user_id
      AND cancelled_at IS NULL
      AND deleted_at IS NULL;
    
    IF NOT FOUND THEN
        RETURN QUERY SELECT 
            false,
            'Appointment not found or already cancelled',
            NULL::JSONB;
        RETURN;
    END IF;
    
    -- Check if appointment is in the future
    IF v_appointment.start_time < NOW() THEN
        RETURN QUERY SELECT 
            false,
            'Cannot cancel past appointments',
            NULL::JSONB;
        RETURN;
    END IF;
    
    -- Soft delete (cancel)
    UPDATE appointments
    SET 
        cancelled_at = NOW(),
        cancellation_reason = p_reason,
        cancelled_by = p_user_id,
        status = 'cancelled'
    WHERE id = p_appointment_id;
    
    -- Log cancellation
    INSERT INTO event_logs (
        event_type,
        user_id,
        professional_id,
        metadata,
        created_at
    ) VALUES (
        'appointment_cancelled',
        p_user_id,
        v_appointment.professional_id,
        jsonb_build_object(
            'appointment_id', p_appointment_id,
            'original_start', v_appointment.start_time,
            'reason', p_reason
        ),
        NOW()
    );
    
    RETURN QUERY SELECT 
        true,
        'Appointment cancelled successfully',
        to_jsonb(v_appointment);
END;
$$ LANGUAGE plpgsql;

-- 5. View for active appointments (excludes cancelled and deleted)
CREATE OR REPLACE VIEW active_appointments AS
SELECT 
    a.*,
    u.name as user_name,
    u.telegram_id,
    p.name as professional_name
FROM appointments a
JOIN users u ON u.id = a.user_id
JOIN professionals p ON p.id = a.professional_id
WHERE a.cancelled_at IS NULL
  AND a.deleted_at IS NULL
  AND a.status != 'cancelled';

-- 6. Analytics query: Cancellation rate
CREATE OR REPLACE VIEW appointment_analytics AS
SELECT 
    DATE_TRUNC('day', created_at) as date,
    COUNT(*) FILTER (WHERE status = 'confirmed') as confirmed,
    COUNT(*) FILTER (WHERE status = 'cancelled') as cancelled,
    COUNT(*) FILTER (WHERE status = 'pending') as pending,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE status = 'cancelled') / 
        NULLIF(COUNT(*), 0), 
        2
    ) as cancellation_rate
FROM appointments
WHERE created_at >= NOW() - INTERVAL '30 days'
GROUP BY DATE_TRUNC('day', created_at)
ORDER BY date DESC;

-- 7. Cleanup old cancelled appointments (optional - run monthly)
-- DELETE appointments older than 1 year that are cancelled
-- 
-- DELETE FROM appointments
-- WHERE cancelled_at < NOW() - INTERVAL '1 year'
--   AND status = 'cancelled';

-- ============================================================================
-- Usage Examples:
-- ============================================================================

-- Cancel an appointment
-- SELECT * FROM cancel_appointment(
--     'appointment-uuid',
--     'user-uuid',
--     'User requested cancellation'
-- );

-- Get active appointments for a professional
-- SELECT * FROM active_appointments
-- WHERE professional_id = 'uuid'
--   AND start_time >= NOW()
-- ORDER BY start_time;

-- Check cancellation rate
-- SELECT * FROM appointment_analytics
-- WHERE date >= NOW() - INTERVAL '7 days';

-- ============================================================================
-- Verification:
-- ============================================================================

-- Verify columns added
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'appointments' 
  AND column_name IN ('cancelled_at', 'cancellation_reason', 'cancelled_by');

-- Verify index created
SELECT indexname, indexdef 
FROM pg_indexes 
WHERE tablename = 'appointments' 
  AND indexname = 'idx_appointments_active';

-- Test cancellation function
-- SELECT * FROM cancel_appointment(
--     (SELECT id FROM appointments WHERE status = 'confirmed' LIMIT 1),
--     (SELECT user_id FROM appointments WHERE status = 'confirmed' LIMIT 1),
--     'Test cancellation'
-- );
