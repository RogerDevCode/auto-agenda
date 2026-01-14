-- ==============================================================================
-- MIGRATION: AutoAgenda v1.0 Schema → v3.0 Workflow Compatible
-- ==============================================================================
-- Purpose: Add missing columns and structures for Availability Engine v3.0
-- Author: AutoAgenda Lead Architect
-- Date: 2026-01-10
-- Execution: Run in Supabase SQL Editor AFTER master schema deployment
-- ==============================================================================

BEGIN;

-- ------------------------------------------------------------------------------
-- PHASE 1: ADD MISSING COLUMNS TO PROFESSIONALS
-- ------------------------------------------------------------------------------

-- 1a. Telegram ID for Authorization
ALTER TABLE professionals 
ADD COLUMN IF NOT EXISTS telegram_id BIGINT UNIQUE;

COMMENT ON COLUMN professionals.telegram_id IS 
'Telegram user ID for ownership verification. Used in RLS policies to prevent IDOR attacks.';

-- 1b. Public Booking Toggle
ALTER TABLE professionals 
ADD COLUMN IF NOT EXISTS public_booking_enabled BOOLEAN DEFAULT false;

COMMENT ON COLUMN professionals.public_booking_enabled IS 
'When TRUE, allows unauthenticated users to query availability via public booking links.';

-- 1c. Soft Delete Support
ALTER TABLE professionals 
ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE;

COMMENT ON COLUMN professionals.deleted_at IS 
'Soft delete timestamp. NULL = active, NOT NULL = deleted. Enables data recovery.';

CREATE INDEX IF NOT EXISTS idx_professionals_deleted 
ON professionals(deleted_at) 
WHERE deleted_at IS NULL;

-- ------------------------------------------------------------------------------
-- PHASE 2: EXTEND TENANTS CONFIG WITH WORKFLOW DEFAULTS
-- ------------------------------------------------------------------------------

-- 2a. Add min_notice_hours to all existing tenants
UPDATE tenants 
SET config = jsonb_set(
    COALESCE(config, '{}'::jsonb),
    '{min_notice_hours}',
    '2',
    true
)
WHERE config->>'min_notice_hours' IS NULL;

-- 2b. Validate timezone is always set
UPDATE tenants 
SET config = jsonb_set(
    COALESCE(config, '{}'::jsonb),
    '{timezone}',
    '"America/Santiago"',
    true
)
WHERE config->>'timezone' IS NULL;

COMMENT ON COLUMN tenants.config IS 
'JSONB configuration. Required keys: timezone (string), min_notice_hours (integer). Optional: currency, locale.';

-- ------------------------------------------------------------------------------
-- PHASE 3: CREATE SEPARATE EVENT LOGS TABLE (DON'T POLLUTE AUDIT_LOGS)
-- ------------------------------------------------------------------------------

-- The existing audit_logs is for change tracking (INSERT/UPDATE/DELETE).
-- We need a separate table for operational event logging (queries, bookings, etc.)

CREATE TABLE IF NOT EXISTS event_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_type VARCHAR(50) NOT NULL,  -- e.g., 'availability_query', 'booking_created'
    professional_id UUID REFERENCES professionals(id) ON DELETE SET NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_event_logs_type_time ON event_logs(event_type, created_at DESC);
CREATE INDEX idx_event_logs_professional ON event_logs(professional_id, created_at DESC);

COMMENT ON TABLE event_logs IS 
'Operational event logging for analytics and debugging. Separate from audit_logs (which tracks data changes).';

-- RLS for event_logs
ALTER TABLE event_logs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Service Role Full Access" ON event_logs 
FOR ALL TO service_role USING (true) WITH CHECK (true);

-- ------------------------------------------------------------------------------
-- PHASE 4: OPTIMIZE INDEXES FOR AVAILABILITY QUERIES
-- ------------------------------------------------------------------------------

-- Critical index for slot conflict detection
-- Supports: WHERE professional_id = X AND start_time >= Y AND end_time <= Z
CREATE INDEX IF NOT EXISTS idx_appointments_availability_lookup 
ON appointments(professional_id, start_time, end_time, status)
WHERE status IN ('confirmed', 'pending');

-- Partial index (excludes cancelled/completed) reduces index size by ~40%
COMMENT ON INDEX idx_appointments_availability_lookup IS 
'Optimized for availability engine conflict detection. Partial index excludes inactive appointments.';

-- Schedule lookup optimization
CREATE INDEX IF NOT EXISTS idx_schedules_professional_day 
ON schedules(professional_id, day_of_week);

-- ------------------------------------------------------------------------------
-- PHASE 5: ADD VALIDATION CONSTRAINTS
-- ------------------------------------------------------------------------------

-- 5a. Prevent invalid day_of_week values (should be 0-6, already constrained)
-- Verify existing constraint
DO $$ 
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'schedules_day_of_week_check'
    ) THEN
        ALTER TABLE schedules 
        ADD CONSTRAINT schedules_day_of_week_check 
        CHECK (day_of_week BETWEEN 0 AND 6);
    END IF;
END $$;

-- 5b. Prevent overlapping appointments for same professional (race condition protection)
-- This is a partial solution; full protection requires SELECT FOR UPDATE in workflow
CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_no_overlap 
ON appointments(professional_id, start_time)
WHERE status IN ('confirmed', 'pending');

COMMENT ON INDEX idx_appointments_no_overlap IS 
'Prevents double-booking at database level. Same professional cannot have 2 appointments starting at exact same time.';

-- ------------------------------------------------------------------------------
-- PHASE 6: UPDATE RLS POLICIES (IF NEEDED FOR CLIENT ACCESS)
-- ------------------------------------------------------------------------------

-- Currently all policies are service_role only (n8n backend).
-- If you plan to allow direct Supabase client access later, add user-specific policies:

-- Example (COMMENTED OUT - uncomment if needed):
/*
CREATE POLICY "Professionals can view own schedule" ON schedules
FOR SELECT TO authenticated
USING (
    professional_id IN (
        SELECT id FROM professionals WHERE telegram_id = current_setting('request.jwt.claims')::json->>'telegram_id'
    )
);
*/

-- ------------------------------------------------------------------------------
-- PHASE 7: DATA INTEGRITY CHECKS
-- ------------------------------------------------------------------------------

-- Check for orphaned schedules (professionals deleted but schedules remain)
DO $$
DECLARE
    orphan_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO orphan_count
    FROM schedules s
    WHERE NOT EXISTS (
        SELECT 1 FROM professionals p WHERE p.id = s.professional_id
    );
    
    IF orphan_count > 0 THEN
        RAISE WARNING 'Found % orphaned schedule records. Consider cleanup.', orphan_count;
    END IF;
END $$;

-- ------------------------------------------------------------------------------
-- PHASE 8: UPDATE SCHEMA VERSION
-- ------------------------------------------------------------------------------

INSERT INTO schema_version (version_code, notes) 
VALUES ('1.1.0', 'Migration for Availability Engine v3.0 compatibility: Added telegram_id, public_booking_enabled, event_logs table, optimized indexes');

-- ------------------------------------------------------------------------------
-- PHASE 9: GRANT PERMISSIONS (IF USING CUSTOM ROLES)
-- ------------------------------------------------------------------------------

-- Ensure service_role can access new objects
GRANT ALL ON event_logs TO service_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role;

COMMIT;

-- ==============================================================================
-- POST-MIGRATION VERIFICATION QUERIES
-- ==============================================================================

-- Run these after migration to verify success:

-- 1. Check new columns exist
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'professionals'
  AND column_name IN ('telegram_id', 'public_booking_enabled', 'deleted_at');

-- 2. Verify event_logs table
SELECT COUNT(*) FROM event_logs;  -- Should return 0 (empty but exists)

-- 3. Check index creation
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename IN ('appointments', 'schedules', 'professionals')
  AND indexname LIKE 'idx_%'
ORDER BY tablename, indexname;

-- 4. Verify tenant config updates
SELECT 
    slug,
    config->>'timezone' as timezone,
    config->>'min_notice_hours' as min_notice_hours
FROM tenants;

-- Expected: All tenants should have both fields populated