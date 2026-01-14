-- ============================================================================
-- CLEANUP SCRIPT - Limpiar Base de Datos Existente
-- ============================================================================
-- ADVERTENCIA: Este script ELIMINARÁ todas las tablas y datos de AutoAgenda
-- Solo ejecutar en desarrollo/testing, NUNCA en producción con datos reales
-- ============================================================================

-- Desactivar foreign key checks temporalmente
SET session_replication_role = 'replica';

-- ============================================================================
-- ELIMINAR TABLAS EN ORDEN INVERSO DE DEPENDENCIAS
-- ============================================================================

DROP TABLE IF EXISTS appointment_status_history CASCADE;
DROP TABLE IF EXISTS appointments CASCADE;
DROP TABLE IF EXISTS schedules CASCADE;
DROP TABLE IF EXISTS services CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS professionals CASCADE;
DROP TABLE IF EXISTS tenants CASCADE;

-- Tablas de monitoreo
DROP TABLE IF EXISTS audit_logs CASCADE;
DROP TABLE IF EXISTS dead_letter_queue CASCADE;
DROP TABLE IF EXISTS validation_metrics CASCADE;
DROP TABLE IF EXISTS idempotency_keys CASCADE;
DROP TABLE IF EXISTS event_logs CASCADE;

-- ============================================================================
-- ELIMINAR VISTAS
-- ============================================================================

DROP VIEW IF EXISTS active_tenants CASCADE;
DROP VIEW IF EXISTS active_users CASCADE;
DROP VIEW IF EXISTS active_professionals CASCADE;
DROP VIEW IF EXISTS active_services CASCADE;
DROP VIEW IF EXISTS active_schedules CASCADE;
DROP VIEW IF EXISTS appointment_metrics CASCADE;
DROP VIEW IF EXISTS professional_metrics CASCADE;
DROP VIEW IF EXISTS appointment_duration_metrics CASCADE;
DROP VIEW IF EXISTS validation_error_summary CASCADE;
DROP VIEW IF EXISTS dlq_unresolved CASCADE;
DROP VIEW IF EXISTS active_appointments CASCADE;
DROP VIEW IF EXISTS deleted_appointments CASCADE;

-- ============================================================================
-- ELIMINAR FUNCIONES
-- ============================================================================

DROP FUNCTION IF EXISTS soft_delete_record(TEXT, UUID) CASCADE;
DROP FUNCTION IF EXISTS trigger_audit_log() CASCADE;
DROP FUNCTION IF EXISTS change_appointment_status(UUID, VARCHAR, VARCHAR, TEXT, JSONB) CASCADE;
DROP FUNCTION IF EXISTS mark_no_shows() CASCADE;
DROP FUNCTION IF EXISTS cancel_appointment(UUID, TEXT) CASCADE;
DROP FUNCTION IF EXISTS validate_rut(VARCHAR) CASCADE;
DROP FUNCTION IF EXISTS log_status_change() CASCADE;
DROP FUNCTION IF EXISTS cleanup_idempotency_keys() CASCADE;
DROP FUNCTION IF EXISTS cleanup_validation_metrics() CASCADE;
DROP FUNCTION IF EXISTS log_to_dlq(VARCHAR, TEXT, JSONB) CASCADE;

-- ============================================================================
-- ELIMINAR TRIGGERS
-- ============================================================================

DROP TRIGGER IF EXISTS trg_log_status_change ON appointments;

-- ============================================================================
-- ELIMINAR ÍNDICES HUÉRFANOS
-- ============================================================================

DROP INDEX IF EXISTS idx_appointments_professional_time CASCADE;
DROP INDEX IF EXISTS idx_appointments_user_time CASCADE;
DROP INDEX IF EXISTS idx_appointments_status CASCADE;
DROP INDEX IF EXISTS idx_appointments_deleted_at CASCADE;
DROP INDEX IF EXISTS idx_schedules_professional_day CASCADE;
DROP INDEX IF EXISTS idx_users_telegram_id CASCADE;
DROP INDEX IF EXISTS idx_users_professional CASCADE;
DROP INDEX IF EXISTS idx_professionals_tenant CASCADE;
DROP INDEX IF EXISTS idx_services_professional CASCADE;
DROP INDEX IF EXISTS idx_status_history_appointment CASCADE;
DROP INDEX IF EXISTS idx_status_history_status CASCADE;
DROP INDEX IF EXISTS idx_dlq_severity_created CASCADE;
DROP INDEX IF EXISTS idx_validation_metrics_error_type CASCADE;
DROP INDEX IF EXISTS idx_idempotency_keys_key CASCADE;
DROP INDEX IF EXISTS idx_event_logs_type_time CASCADE;

-- Reactivar foreign key checks
SET session_replication_role = 'origin';

-- ============================================================================
-- VERIFICACIÓN
-- ============================================================================

-- Listar tablas restantes (debe estar vacío o solo tablas del sistema)
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public'
  AND table_type = 'BASE TABLE';

-- Listar vistas restantes
SELECT table_name 
FROM information_schema.views 
WHERE table_schema = 'public';

-- Listar funciones restantes
SELECT routine_name 
FROM information_schema.routines 
WHERE routine_schema = 'public'
  AND routine_type = 'FUNCTION';

-- Mensaje de confirmación
DO $$
BEGIN
    RAISE NOTICE '============================================';
    RAISE NOTICE 'CLEANUP COMPLETADO';
    RAISE NOTICE 'Base de datos limpia y lista para migraciones';
    RAISE NOTICE '============================================';
END $$;
