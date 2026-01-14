-- ============================================================================
-- APPOINTMENT STATUS FLOW ENHANCEMENT
-- Implementación de flujo de estados mejorado con transiciones
-- ============================================================================
-- Fecha: 2026-01-12
-- Objetivo: Mejorar tracking de estados de citas para métricas y operación
-- ============================================================================

BEGIN;

-- ============================================================================
-- 1. ACTUALIZAR CONSTRAINT DE STATUS
-- ============================================================================

-- Eliminar constraint antiguo si existe
ALTER TABLE appointments 
DROP CONSTRAINT IF EXISTS chk_appointments_status;

-- Agregar nuevo constraint con estados mejorados
ALTER TABLE appointments
ADD CONSTRAINT chk_appointments_status
CHECK (status IN (
    'pending',        -- PENDIENTE: Recién creada, esperando confirmación
    'confirmed',      -- CONFIRMADA: Confirmada por paciente/sistema
    'in_progress',    -- EN CURSO: Cita actualmente en progreso
    'completed',      -- COMPLETADA: Cita finalizada exitosamente
    'cancelled',      -- CANCELADA: Cancelada por paciente o profesional
    'rescheduled',    -- REPROGRAMADA: Movida a otra fecha/hora
    'no_show'         -- NO ASISTIÓ: Paciente no se presentó
));

-- ============================================================================
-- 2. AGREGAR CAMPOS PARA TRACKING
-- ============================================================================

-- Timestamp de cada transición de estado
ALTER TABLE appointments
ADD COLUMN IF NOT EXISTS confirmed_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS started_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS completed_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS cancelled_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS rescheduled_at TIMESTAMP WITH TIME ZONE,
ADD COLUMN IF NOT EXISTS no_show_at TIMESTAMP WITH TIME ZONE;

-- Razón de cancelación/reprogramación
ALTER TABLE appointments
ADD COLUMN IF NOT EXISTS cancellation_reason TEXT,
ADD COLUMN IF NOT EXISTS rescheduled_to_appointment_id UUID REFERENCES appointments(id);

-- Usuario que realizó la acción (para auditoría)
ALTER TABLE appointments
ADD COLUMN IF NOT EXISTS last_status_changed_by VARCHAR(100),
ADD COLUMN IF NOT EXISTS last_status_changed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

-- ============================================================================
-- 3. TABLA DE HISTORIAL DE TRANSICIONES
-- ============================================================================

CREATE TABLE IF NOT EXISTS appointment_status_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    appointment_id UUID NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
    from_status VARCHAR(20),
    to_status VARCHAR(20) NOT NULL,
    changed_by VARCHAR(100),
    reason TEXT,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Índices para queries de historial
CREATE INDEX IF NOT EXISTS idx_status_history_appointment 
ON appointment_status_history(appointment_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_status_history_status 
ON appointment_status_history(to_status, created_at DESC);

-- ============================================================================
-- 4. FUNCIÓN PARA CAMBIAR STATUS CON VALIDACIÓN
-- ============================================================================

CREATE OR REPLACE FUNCTION change_appointment_status(
    p_appointment_id UUID,
    p_new_status VARCHAR(20),
    p_changed_by VARCHAR(100) DEFAULT NULL,
    p_reason TEXT DEFAULT NULL,
    p_metadata JSONB DEFAULT NULL
)
RETURNS TABLE(
    success BOOLEAN,
    message TEXT,
    old_status VARCHAR(20),
    new_status VARCHAR(20)
) AS $$
DECLARE
    v_current_status VARCHAR(20);
    v_allowed BOOLEAN := FALSE;
BEGIN
    -- Obtener status actual
    SELECT status INTO v_current_status
    FROM appointments
    WHERE id = p_appointment_id;
    
    IF NOT FOUND THEN
        RETURN QUERY SELECT FALSE, 'Appointment not found', NULL::VARCHAR(20), NULL::VARCHAR(20);
        RETURN;
    END IF;
    
    -- Validar transiciones permitidas
    v_allowed := CASE
        -- Desde PENDING
        WHEN v_current_status = 'pending' AND p_new_status IN ('confirmed', 'cancelled') THEN TRUE
        
        -- Desde CONFIRMED
        WHEN v_current_status = 'confirmed' AND p_new_status IN ('in_progress', 'cancelled', 'rescheduled', 'no_show') THEN TRUE
        
        -- Desde IN_PROGRESS
        WHEN v_current_status = 'in_progress' AND p_new_status IN ('completed', 'cancelled') THEN TRUE
        
        -- Desde COMPLETED (solo auditoría)
        WHEN v_current_status = 'completed' AND p_new_status IN ('cancelled') THEN TRUE
        
        -- Mismo status (no-op)
        WHEN v_current_status = p_new_status THEN TRUE
        
        ELSE FALSE
    END;
    
    IF NOT v_allowed THEN
        RETURN QUERY SELECT 
            FALSE, 
            format('Invalid transition from %s to %s', v_current_status, p_new_status),
            v_current_status,
            NULL::VARCHAR(20);
        RETURN;
    END IF;
    
    -- Actualizar appointment
    UPDATE appointments
    SET 
        status = p_new_status,
        last_status_changed_by = p_changed_by,
        last_status_changed_at = NOW(),
        confirmed_at = CASE WHEN p_new_status = 'confirmed' THEN NOW() ELSE confirmed_at END,
        started_at = CASE WHEN p_new_status = 'in_progress' THEN NOW() ELSE started_at END,
        completed_at = CASE WHEN p_new_status = 'completed' THEN NOW() ELSE completed_at END,
        cancelled_at = CASE WHEN p_new_status = 'cancelled' THEN NOW() ELSE cancelled_at END,
        rescheduled_at = CASE WHEN p_new_status = 'rescheduled' THEN NOW() ELSE rescheduled_at END,
        no_show_at = CASE WHEN p_new_status = 'no_show' THEN NOW() ELSE no_show_at END,
        cancellation_reason = CASE WHEN p_new_status IN ('cancelled', 'rescheduled') THEN p_reason ELSE cancellation_reason END
    WHERE id = p_appointment_id;
    
    -- Registrar en historial
    INSERT INTO appointment_status_history (
        appointment_id,
        from_status,
        to_status,
        changed_by,
        reason,
        metadata
    ) VALUES (
        p_appointment_id,
        v_current_status,
        p_new_status,
        p_changed_by,
        p_reason,
        p_metadata
    );
    
    RETURN QUERY SELECT TRUE, 'Status updated successfully', v_current_status, p_new_status;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 5. VISTAS PARA MÉTRICAS
-- ============================================================================

-- Vista: Métricas generales de citas
CREATE OR REPLACE VIEW appointment_metrics AS
SELECT 
    DATE_TRUNC('day', created_at) as date,
    COUNT(*) as total_appointments,
    COUNT(*) FILTER (WHERE status = 'pending') as pending_count,
    COUNT(*) FILTER (WHERE status = 'confirmed') as confirmed_count,
    COUNT(*) FILTER (WHERE status = 'completed') as completed_count,
    COUNT(*) FILTER (WHERE status = 'cancelled') as cancelled_count,
    COUNT(*) FILTER (WHERE status = 'rescheduled') as rescheduled_count,
    COUNT(*) FILTER (WHERE status = 'no_show') as no_show_count,
    ROUND(COUNT(*) FILTER (WHERE status = 'cancelled')::NUMERIC / NULLIF(COUNT(*), 0) * 100, 2) as cancellation_rate,
    ROUND(COUNT(*) FILTER (WHERE status = 'no_show')::NUMERIC / NULLIF(COUNT(*), 0) * 100, 2) as no_show_rate,
    ROUND(COUNT(*) FILTER (WHERE status = 'completed')::NUMERIC / NULLIF(COUNT(*), 0) * 100, 2) as completion_rate
FROM appointments
WHERE created_at >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY DATE_TRUNC('day', created_at)
ORDER BY date DESC;

-- Vista: Métricas por profesional
CREATE OR REPLACE VIEW professional_metrics AS
SELECT 
    p.id as professional_id,
    p.name as professional_name,
    COUNT(a.id) as total_appointments,
    COUNT(*) FILTER (WHERE a.status = 'completed') as completed_count,
    COUNT(*) FILTER (WHERE a.status = 'cancelled') as cancelled_count,
    COUNT(*) FILTER (WHERE a.status = 'no_show') as no_show_count,
    ROUND(COUNT(*) FILTER (WHERE a.status = 'cancelled')::NUMERIC / NULLIF(COUNT(a.id), 0) * 100, 2) as cancellation_rate,
    ROUND(COUNT(*) FILTER (WHERE a.status = 'no_show')::NUMERIC / NULLIF(COUNT(a.id), 0) * 100, 2) as no_show_rate,
    ROUND(COUNT(*) FILTER (WHERE a.status = 'completed')::NUMERIC / NULLIF(COUNT(a.id), 0) * 100, 2) as completion_rate
FROM professionals p
LEFT JOIN appointments a ON p.id = a.professional_id
WHERE a.created_at >= CURRENT_DATE - INTERVAL '30 days' OR a.created_at IS NULL
GROUP BY p.id, p.name;

-- Vista: Tiempo promedio en cada estado
CREATE OR REPLACE VIEW appointment_duration_metrics AS
SELECT 
    AVG(EXTRACT(EPOCH FROM (confirmed_at - created_at)) / 60) as avg_minutes_to_confirm,
    AVG(EXTRACT(EPOCH FROM (started_at - confirmed_at)) / 60) as avg_minutes_confirmed_to_start,
    AVG(EXTRACT(EPOCH FROM (completed_at - started_at)) / 60) as avg_minutes_in_progress,
    AVG(EXTRACT(EPOCH FROM (completed_at - created_at)) / 60) as avg_total_minutes
FROM appointments
WHERE status = 'completed'
  AND created_at >= CURRENT_DATE - INTERVAL '30 days';

-- ============================================================================
-- 6. FUNCIÓN PARA MARCAR NO-SHOWS AUTOMÁTICAMENTE
-- ============================================================================

CREATE OR REPLACE FUNCTION mark_no_shows()
RETURNS TABLE(
    appointment_id UUID,
    patient_name VARCHAR(255),
    professional_name VARCHAR(255),
    appointment_time TIMESTAMP WITH TIME ZONE
) AS $$
BEGIN
    -- Marcar como no_show las citas confirmadas que pasaron hace más de 30 minutos
    RETURN QUERY
    WITH updated AS (
        UPDATE appointments a
        SET 
            status = 'no_show',
            no_show_at = NOW(),
            last_status_changed_by = 'SYSTEM',
            last_status_changed_at = NOW()
        WHERE a.status = 'confirmed'
          AND a.start_time < NOW() - INTERVAL '30 minutes'
        RETURNING a.id, a.user_id, a.professional_id, a.start_time
    )
    SELECT 
        u.id,
        us.name,
        p.name,
        u.start_time
    FROM updated u
    JOIN users us ON u.user_id = us.id
    JOIN professionals p ON u.professional_id = p.id;
    
    -- Registrar en historial
    INSERT INTO appointment_status_history (
        appointment_id,
        from_status,
        to_status,
        changed_by,
        reason
    )
    SELECT 
        id,
        'confirmed',
        'no_show',
        'SYSTEM',
        'Automatic no-show detection'
    FROM appointments
    WHERE status = 'no_show'
      AND no_show_at >= NOW() - INTERVAL '1 minute';
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 7. ACTUALIZAR DATOS EXISTENTES
-- ============================================================================

-- Migrar estados antiguos a nuevos
UPDATE appointments
SET 
    status = CASE 
        WHEN status = 'pending' THEN 'pending'
        WHEN status = 'confirmed' THEN 'confirmed'
        WHEN status = 'completed' THEN 'completed'
        WHEN status = 'cancelled' THEN 'cancelled'
        ELSE 'pending'
    END,
    confirmed_at = CASE WHEN status = 'confirmed' THEN updated_at END,
    completed_at = CASE WHEN status = 'completed' THEN updated_at END,
    cancelled_at = CASE WHEN status = 'cancelled' THEN updated_at END;

-- ============================================================================
-- 8. TRIGGER PARA AUTO-LOGGING DE CAMBIOS
-- ============================================================================

CREATE OR REPLACE FUNCTION log_status_change()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status IS DISTINCT FROM NEW.status THEN
        INSERT INTO appointment_status_history (
            appointment_id,
            from_status,
            to_status,
            changed_by,
            reason
        ) VALUES (
            NEW.id,
            OLD.status,
            NEW.status,
            NEW.last_status_changed_by,
            NEW.cancellation_reason
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_log_status_change ON appointments;
CREATE TRIGGER trg_log_status_change
    AFTER UPDATE ON appointments
    FOR EACH ROW
    WHEN (OLD.status IS DISTINCT FROM NEW.status)
    EXECUTE FUNCTION log_status_change();

COMMIT;

-- ============================================================================
-- VERIFICACIÓN
-- ============================================================================

-- Ver estados disponibles (Desde Constraint)
SELECT substring(pg_get_constraintdef(oid), 'CHECK \((.*)\)') as constraint_def
FROM pg_constraint
WHERE conname = 'chk_appointments_status';

-- Ver métricas actuales
SELECT * FROM appointment_metrics LIMIT 10;

-- Ver métricas por profesional
SELECT * FROM professional_metrics;

-- Test de cambio de status
-- SELECT * FROM change_appointment_status(
--     'appointment-id-here',
--     'confirmed',
--     'SYSTEM',
--     'Auto-confirmed'
-- );
