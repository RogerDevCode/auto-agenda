-- ============================================================================
-- MIGRATION: RLS HARDENING (The Guardian)
-- ============================================================================
-- Purpose: Enforce security at the row level
-- ============================================================================

BEGIN;

-- 1. Enable RLS on all tables
ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE professionals ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE services ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE event_logs ENABLE ROW LEVEL SECURITY;

-- 2. Create "Service Role" Policies (Bypass for n8n/Backend)
-- Supabase 'service_role' key bypasses RLS automatically, but explicit policies act as documentation/safeguard

CREATE POLICY "Service Role Full Access: Tenants" ON tenants FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service Role Full Access: Professionals" ON professionals FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service Role Full Access: Users" ON users FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service Role Full Access: Schedules" ON schedules FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service Role Full Access: Services" ON services FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service Role Full Access: Appointments" ON appointments FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service Role Full Access: Audit" ON audit_logs FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service Role Full Access: Events" ON event_logs FOR ALL TO service_role USING (true) WITH CHECK (true);

-- 3. Public Read Policies (For Public Booking)
-- Only allow reading non-deleted professionals/services/schedules
-- Note: 'anon' role is used for public requests

CREATE POLICY "Public Read: Professionals" ON professionals
FOR SELECT TO anon, authenticated
USING (deleted_at IS NULL AND active = true);

CREATE POLICY "Public Read: Services" ON services
FOR SELECT TO anon, authenticated
USING (deleted_at IS NULL AND active = true);

CREATE POLICY "Public Read: Schedules" ON schedules
FOR SELECT TO anon, authenticated
USING (deleted_at IS NULL AND active = true);

-- 4. User Policies (If we had direct user auth)
-- Placeholder for future expansion (e.g., users can see own appointments)
-- CREATE POLICY "Users View Own Appointments" ON appointments
-- FOR SELECT TO authenticated
-- USING (auth.uid() = user_id);

COMMIT;
