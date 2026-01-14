-- ============================================================================
-- HIGH-04: Index Verification and Optimization
-- ============================================================================
-- Purpose: Verify that database indexes are being used efficiently
-- Run these queries in Supabase SQL Editor to check index usage
-- ============================================================================

-- 1. Check if indexes exist
SELECT 
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename IN ('appointments', 'schedules', 'professionals', 'users', 'request_logs')
ORDER BY tablename, indexname;

-- Expected indexes:
-- - idx_appointments_availability_lookup (appointments)
-- - idx_appointments_no_overlap (appointments)
-- - idx_schedules_professional_day (schedules)
-- - idx_professionals_deleted (professionals)
-- - idx_event_logs_type_time (event_logs)

-- ============================================================================
-- 2. Verify index usage on critical queries
-- ============================================================================

-- Test 1: Conflict check query (used in booking transaction)
EXPLAIN ANALYZE 
SELECT COUNT(*) as conflict_count 
FROM appointments 
WHERE professional_id = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4'::uuid 
  AND status IN ('confirmed', 'pending') 
  AND start_time < '2026-01-13T10:30:00-03:00'::timestamptz 
  AND end_time > '2026-01-13T10:00:00-03:00'::timestamptz
FOR UPDATE;

-- ✅ Expected: Should use "idx_appointments_availability_lookup"
-- ❌ If shows "Seq Scan", index is not being used

-- Test 2: Schedule lookup (used in availability engine)
EXPLAIN ANALYZE
SELECT 
    p.id as professional_id,
    s.day_of_week,
    s.start_time,
    s.end_time,
    s.slot_duration_minutes
FROM professionals p
INNER JOIN schedules s ON s.professional_id = p.id
WHERE p.id = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4'::uuid
  AND p.deleted_at IS NULL
ORDER BY s.day_of_week, s.start_time;

-- ✅ Expected: Should use "idx_schedules_professional_day"

-- Test 3: Rate limiting check
EXPLAIN ANALYZE
SELECT COUNT(*) 
FROM request_logs 
WHERE telegram_id = 5391760292 
  AND created_at > NOW() - INTERVAL '1 minute';

-- ✅ Expected: Should use index on telegram_id + created_at

-- ============================================================================
-- 3. Create missing indexes if needed
-- ============================================================================

-- Index for request_logs rate limiting
CREATE INDEX IF NOT EXISTS idx_request_logs_rate_limit 
ON request_logs(telegram_id, created_at DESC);

-- Index for event_logs queries
CREATE INDEX IF NOT EXISTS idx_event_logs_professional 
ON event_logs(professional_id, created_at DESC);

-- Composite index for users table
CREATE INDEX IF NOT EXISTS idx_users_telegram_lookup 
ON users(telegram_id) WHERE is_blocked = false;

-- ============================================================================
-- 4. Analyze table statistics (helps query planner)
-- ============================================================================

ANALYZE appointments;
ANALYZE schedules;
ANALYZE professionals;
ANALYZE users;
ANALYZE request_logs;
ANALYZE event_logs;

-- ============================================================================
-- 5. Check index bloat (maintenance)
-- ============================================================================

SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS total_size,
    pg_size_pretty(pg_indexes_size(schemaname||'.'||tablename)) AS indexes_size,
    ROUND(100.0 * pg_indexes_size(schemaname||'.'||tablename) / 
          NULLIF(pg_total_relation_size(schemaname||'.'||tablename), 0), 2) AS index_ratio
FROM pg_tables
WHERE schemaname = 'public'
  AND tablename IN ('appointments', 'schedules', 'professionals', 'users')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- ✅ Healthy: index_ratio between 10-30%
-- ⚠️ Warning: index_ratio > 50% (consider REINDEX)

-- ============================================================================
-- 6. Performance recommendations
-- ============================================================================

-- If queries are slow, run:
-- REINDEX TABLE appointments;
-- VACUUM ANALYZE appointments;

-- Monitor query performance:
-- SELECT * FROM pg_stat_user_tables WHERE schemaname = 'public';
-- SELECT * FROM pg_stat_user_indexes WHERE schemaname = 'public';
