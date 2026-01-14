-- ============================================================================
-- MIGRATION: AUDIT SYSTEM (The Historian)
-- ============================================================================
-- Purpose: Track every change (INSERT/UPDATE/DELETE) in JSONB format
-- ============================================================================

BEGIN;

-- 1. Create Generic Audit Log Table
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name TEXT NOT NULL,
    record_id UUID NOT NULL,
    operation TEXT NOT NULL, -- INSERT, UPDATE, DELETE
    old_data JSONB,
    new_data JSONB,
    changed_by TEXT DEFAULT 'system', -- Can be updated by app context
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_record ON audit_logs(table_name, record_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_time ON audit_logs(changed_at DESC);

-- 2. Generic Trigger Function
CREATE OR REPLACE FUNCTION trigger_audit_log()
RETURNS TRIGGER AS $$
DECLARE
    _old_data JSONB;
    _new_data JSONB;
BEGIN
    IF (TG_OP = 'DELETE') THEN
        _old_data = to_jsonb(OLD);
        INSERT INTO audit_logs (table_name, record_id, operation, old_data)
        VALUES (TG_TABLE_NAME, OLD.id, TG_OP, _old_data);
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        _old_data = to_jsonb(OLD);
        _new_data = to_jsonb(NEW);
        
        -- Optimization: Only log if changes detected
        IF _old_data IS DISTINCT FROM _new_data THEN
            INSERT INTO audit_logs (table_name, record_id, operation, old_data, new_data)
            VALUES (TG_TABLE_NAME, NEW.id, TG_OP, _old_data, _new_data);
        END IF;
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        _new_data = to_jsonb(NEW);
        INSERT INTO audit_logs (table_name, record_id, operation, new_data)
        VALUES (TG_TABLE_NAME, NEW.id, TG_OP, _new_data);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- 3. Attach Triggers to Critical Tables

-- Tenants
DROP TRIGGER IF EXISTS audit_tenants ON tenants;
CREATE TRIGGER audit_tenants
AFTER INSERT OR UPDATE OR DELETE ON tenants
FOR EACH ROW EXECUTE FUNCTION trigger_audit_log();

-- Users
DROP TRIGGER IF EXISTS audit_users ON users;
CREATE TRIGGER audit_users
AFTER INSERT OR UPDATE OR DELETE ON users
FOR EACH ROW EXECUTE FUNCTION trigger_audit_log();

-- Professionals
DROP TRIGGER IF EXISTS audit_professionals ON professionals;
CREATE TRIGGER audit_professionals
AFTER INSERT OR UPDATE OR DELETE ON professionals
FOR EACH ROW EXECUTE FUNCTION trigger_audit_log();

-- Schedules
DROP TRIGGER IF EXISTS audit_schedules ON schedules;
CREATE TRIGGER audit_schedules
AFTER INSERT OR UPDATE OR DELETE ON schedules
FOR EACH ROW EXECUTE FUNCTION trigger_audit_log();

-- Services
DROP TRIGGER IF EXISTS audit_services ON services;
CREATE TRIGGER audit_services
AFTER INSERT OR UPDATE OR DELETE ON services
FOR EACH ROW EXECUTE FUNCTION trigger_audit_log();

-- Appointments (Note: We already have appointment_status_history, but this tracks FULL row changes)
DROP TRIGGER IF EXISTS audit_appointments ON appointments;
CREATE TRIGGER audit_appointments
AFTER INSERT OR UPDATE OR DELETE ON appointments
FOR EACH ROW EXECUTE FUNCTION trigger_audit_log();

COMMIT;
