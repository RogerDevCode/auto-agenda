-- ============================================================================
-- DEFENSIVE PROGRAMMING - DATABASE CONSTRAINTS
-- Phase 3: Redundant Validation at Database Level
-- ============================================================================

-- 1. Add CHECK constraints for data integrity
ALTER TABLE appointments
ADD CONSTRAINT chk_appointments_time_order 
CHECK (end_time > start_time);

ALTER TABLE appointments
ADD CONSTRAINT chk_appointments_duration
CHECK (EXTRACT(EPOCH FROM (end_time - start_time)) / 60 >= 15);  -- Min 15 minutes

ALTER TABLE appointments
ADD CONSTRAINT chk_appointments_max_duration
CHECK (EXTRACT(EPOCH FROM (end_time - start_time)) / 60 <= 480);  -- Max 8 hours

ALTER TABLE appointments
ADD CONSTRAINT chk_appointments_status
CHECK (status IN ('pending', 'confirmed', 'cancelled', 'completed', 'no_show'));

-- 2. Add constraints to schedules
ALTER TABLE schedules
ADD CONSTRAINT chk_schedules_day_of_week
CHECK (day_of_week BETWEEN 1 AND 7);

ALTER TABLE schedules
ADD CONSTRAINT chk_schedules_time_order
CHECK (end_time > start_time);

ALTER TABLE schedules
ADD CONSTRAINT chk_schedules_slot_duration
CHECK (slot_duration_minutes BETWEEN 15 AND 240);

-- 3. Add constraints to professionals
ALTER TABLE professionals
ADD CONSTRAINT chk_professionals_min_notice
CHECK (min_notice_hours >= 0 AND min_notice_hours <= 168);  -- Max 1 week

-- 4. Add constraints to users
ALTER TABLE users
ADD CONSTRAINT chk_users_telegram_id
CHECK (telegram_id > 0 AND telegram_id <= 9999999999);

-- 5. Create function for RUT validation
CREATE OR REPLACE FUNCTION validate_rut(rut TEXT)
RETURNS BOOLEAN AS $$
DECLARE
    rut_clean TEXT;
    rut_number INTEGER;
    rut_dv CHAR(1);
    calculated_dv CHAR(1);
    sum INTEGER := 0;
    multiplier INTEGER := 2;
    i INTEGER;
BEGIN
    -- Remove formatting
    rut_clean := UPPER(REGEXP_REPLACE(rut, '[^0-9K]', '', 'g'));
    
    -- Validate length
    IF LENGTH(rut_clean) < 2 OR LENGTH(rut_clean) > 9 THEN
        RETURN FALSE;
    END IF;
    
    -- Extract parts
    rut_dv := RIGHT(rut_clean, 1);
    rut_number := LEFT(rut_clean, LENGTH(rut_clean) - 1)::INTEGER;
    
    -- Calculate verification digit
    FOR i IN REVERSE LENGTH(rut_number::TEXT)..1 LOOP
        sum := sum + (SUBSTRING(rut_number::TEXT, i, 1)::INTEGER * multiplier);
        multiplier := multiplier + 1;
        IF multiplier > 7 THEN
            multiplier := 2;
        END IF;
    END LOOP;
    
    calculated_dv := CASE 11 - (sum % 11)
        WHEN 11 THEN '0'
        WHEN 10 THEN 'K'
        ELSE (11 - (sum % 11))::TEXT
    END;
    
    RETURN calculated_dv = rut_dv;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- 6. Add RUT validation constraint
ALTER TABLE users
ADD CONSTRAINT chk_users_valid_rut
CHECK (rut IS NULL OR validate_rut(rut));

-- ============================================================================
-- DEAD LETTER QUEUE (Phase 4)
-- ============================================================================

CREATE TABLE IF NOT EXISTS dead_letter_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workflow_id VARCHAR(50) NOT NULL,
    workflow_name VARCHAR(100),
    node_name VARCHAR(100) NOT NULL,
    error_type VARCHAR(50) NOT NULL,
    error_message TEXT NOT NULL,
    error_code VARCHAR(50),
    input_data JSONB,
    stack_trace TEXT,
    correlation_id VARCHAR(100),
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_retry_at TIMESTAMP WITH TIME ZONE,
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolution_notes TEXT
);

-- Indexes for DLQ
CREATE INDEX idx_dlq_unresolved ON dead_letter_queue(created_at DESC) 
WHERE resolved_at IS NULL;

CREATE INDEX idx_dlq_correlation ON dead_letter_queue(correlation_id)
WHERE correlation_id IS NOT NULL;

CREATE INDEX idx_dlq_workflow ON dead_letter_queue(workflow_id, created_at DESC);

-- ============================================================================
-- VALIDATION METRICS (Phase 4)
-- ============================================================================

CREATE TABLE IF NOT EXISTS validation_metrics (
    id BIGSERIAL PRIMARY KEY,
    workflow_id VARCHAR(50),
    workflow_name VARCHAR(100),
    validation_type VARCHAR(50) NOT NULL,
    field_name VARCHAR(100),
    error_count INTEGER DEFAULT 1,
    last_error_value TEXT,
    last_error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Index for metrics queries
CREATE INDEX idx_validation_metrics_time ON validation_metrics(created_at DESC);
CREATE INDEX idx_validation_metrics_type ON validation_metrics(validation_type, created_at DESC);

-- ============================================================================
-- IDEMPOTENCY KEYS (Phase 3)
-- ============================================================================

CREATE TABLE IF NOT EXISTS idempotency_keys (
    key VARCHAR(64) PRIMARY KEY,
    workflow_id VARCHAR(50) NOT NULL,
    request_data JSONB NOT NULL,
    response_data JSONB,
    status VARCHAR(20) NOT NULL DEFAULT 'processing',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    expires_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() + INTERVAL '24 hours'
);

-- Index for cleanup
CREATE INDEX idx_idempotency_expires ON idempotency_keys(expires_at)
WHERE status = 'completed';

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function to log validation errors
CREATE OR REPLACE FUNCTION log_validation_error(
    p_workflow_id VARCHAR(50),
    p_workflow_name VARCHAR(100),
    p_validation_type VARCHAR(50),
    p_field_name VARCHAR(100),
    p_error_value TEXT,
    p_error_message TEXT
)
RETURNS VOID AS $$
BEGIN
    INSERT INTO validation_metrics (
        workflow_id,
        workflow_name,
        validation_type,
        field_name,
        error_count,
        last_error_value,
        last_error_message,
        created_at,
        updated_at
    ) VALUES (
        p_workflow_id,
        p_workflow_name,
        p_validation_type,
        p_field_name,
        1,
        p_error_value,
        p_error_message,
        NOW(),
        NOW()
    )
    ON CONFLICT (id) DO NOTHING;
END;
$$ LANGUAGE plpgsql;

-- Function to add to dead letter queue
CREATE OR REPLACE FUNCTION add_to_dlq(
    p_workflow_id VARCHAR(50),
    p_workflow_name VARCHAR(100),
    p_node_name VARCHAR(100),
    p_error_type VARCHAR(50),
    p_error_message TEXT,
    p_error_code VARCHAR(50),
    p_input_data JSONB,
    p_stack_trace TEXT,
    p_correlation_id VARCHAR(100)
)
RETURNS UUID AS $$
DECLARE
    v_dlq_id UUID;
BEGIN
    INSERT INTO dead_letter_queue (
        workflow_id,
        workflow_name,
        node_name,
        error_type,
        error_message,
        error_code,
        input_data,
        stack_trace,
        correlation_id,
        created_at
    ) VALUES (
        p_workflow_id,
        p_workflow_name,
        p_node_name,
        p_error_type,
        p_error_message,
        p_error_code,
        p_input_data,
        p_stack_trace,
        p_correlation_id,
        NOW()
    )
    RETURNING id INTO v_dlq_id;
    
    RETURN v_dlq_id;
END;
$$ LANGUAGE plpgsql;

-- Function to check idempotency
CREATE OR REPLACE FUNCTION check_idempotency(
    p_key VARCHAR(64),
    p_workflow_id VARCHAR(50),
    p_request_data JSONB
)
RETURNS TABLE(
    is_duplicate BOOLEAN,
    response_data JSONB,
    status VARCHAR(20)
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        TRUE as is_duplicate,
        ik.response_data,
        ik.status
    FROM idempotency_keys ik
    WHERE ik.key = p_key
      AND ik.expires_at > NOW();
    
    IF NOT FOUND THEN
        -- Insert new key
        INSERT INTO idempotency_keys (key, workflow_id, request_data, status)
        VALUES (p_key, p_workflow_id, p_request_data, 'processing');
        
        RETURN QUERY SELECT FALSE, NULL::JSONB, 'new'::VARCHAR(20);
    END IF;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- MONITORING QUERIES
-- ============================================================================

-- View: Validation error summary
CREATE OR REPLACE VIEW validation_error_summary AS
SELECT 
    validation_type,
    field_name,
    COUNT(*) as error_count,
    MAX(created_at) as last_occurrence,
    array_agg(DISTINCT last_error_message) as error_messages
FROM validation_metrics
WHERE created_at > NOW() - INTERVAL '24 hours'
GROUP BY validation_type, field_name
HAVING COUNT(*) > 5  -- Threshold
ORDER BY error_count DESC;

-- View: Unresolved DLQ items
CREATE OR REPLACE VIEW dlq_unresolved AS
SELECT 
    id,
    workflow_name,
    node_name,
    error_type,
    error_message,
    retry_count,
    max_retries,
    created_at,
    NOW() - created_at as age
FROM dead_letter_queue
WHERE resolved_at IS NULL
ORDER BY created_at DESC;

-- ============================================================================
-- CLEANUP JOBS (Run periodically)
-- ============================================================================

-- Clean expired idempotency keys
CREATE OR REPLACE FUNCTION cleanup_idempotency_keys()
RETURNS INTEGER AS $$
DECLARE
    v_deleted INTEGER;
BEGIN
    DELETE FROM idempotency_keys
    WHERE expires_at < NOW()
      AND status = 'completed';
    
    GET DIAGNOSTICS v_deleted = ROW_COUNT;
    RETURN v_deleted;
END;
$$ LANGUAGE plpgsql;

-- Clean old validation metrics (keep 30 days)
CREATE OR REPLACE FUNCTION cleanup_validation_metrics()
RETURNS INTEGER AS $$
DECLARE
    v_deleted INTEGER;
BEGIN
    DELETE FROM validation_metrics
    WHERE created_at < NOW() - INTERVAL '30 days';
    
    GET DIAGNOSTICS v_deleted = ROW_COUNT;
    RETURN v_deleted;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- VERIFICATION
-- ============================================================================

-- Test constraints
-- SELECT * FROM appointments WHERE end_time <= start_time;  -- Should be empty
-- SELECT * FROM schedules WHERE day_of_week NOT BETWEEN 1 AND 7;  -- Should be empty

-- Test RUT validation
-- SELECT validate_rut('12345678-9');  -- Should return boolean

-- Test DLQ
-- SELECT add_to_dlq('test-wf', 'Test Workflow', 'Test Node', 'TEST_ERROR', 'Test message', 'TEST_001', '{}'::jsonb, 'stack trace', 'corr-123');

-- View unresolved DLQ items
-- SELECT * FROM dlq_unresolved;

-- View validation errors
-- SELECT * FROM validation_error_summary;
