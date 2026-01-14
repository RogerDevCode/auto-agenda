-- ============================================================================
-- MIGRATION: UNIVERSAL SOFT DELETE
-- ============================================================================
-- Purpose: Implement deleted_at column across all entities
-- Logic: Standardize "Active Views" and indexes
-- ============================================================================

BEGIN;

-- 1. Add deleted_at columns
ALTER TABLE tenants ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE services ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE schedules ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE;

-- 2. Create Active Views (Interface for Application)

-- Active Tenants
CREATE OR REPLACE VIEW active_tenants AS
SELECT * FROM tenants WHERE deleted_at IS NULL;

-- Active Users
CREATE OR REPLACE VIEW active_users AS
SELECT * FROM users WHERE deleted_at IS NULL;

-- Active Professionals (Already had column, now adding view)
CREATE OR REPLACE VIEW active_professionals AS
SELECT * FROM professionals WHERE deleted_at IS NULL;

-- Active Services
CREATE OR REPLACE VIEW active_services AS
SELECT * FROM services WHERE deleted_at IS NULL AND active = true;

-- Active Schedules
CREATE OR REPLACE VIEW active_schedules AS
SELECT * FROM schedules WHERE deleted_at IS NULL AND active = true;

-- 3. Soft Delete Functions

CREATE OR REPLACE FUNCTION soft_delete_record(
    _table_name TEXT,
    _id UUID
) RETURNS BOOLEAN AS $$
BEGIN
    EXECUTE format('UPDATE %I SET deleted_at = NOW() WHERE id = $1', _table_name)
    USING _id;
    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- 4. Optimized Indexes (Partial Indexes)

CREATE INDEX IF NOT EXISTS idx_users_active ON users(telegram_id) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_services_active ON services(professional_id) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_schedules_active ON schedules(professional_id, day_of_week) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_professionals_active ON professionals(tenant_id) WHERE deleted_at IS NULL;

COMMIT;
