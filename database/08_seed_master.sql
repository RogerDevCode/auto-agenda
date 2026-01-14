-- ============================================================================
-- AUTOAGENDA - MASTER SEED SCRIPT
-- Datos de Prueba para Desarrollo y Testing
-- ============================================================================
-- Fecha: 2026-01-12
-- Objetivo: Sembrar base de datos con datos de prueba completos
-- Incluye: Tenants, Professionals, Users, Schedules, Services, Appointments
-- ============================================================================

BEGIN;

-- ============================================================================
-- LIMPIAR DATOS EXISTENTES (CUIDADO EN PRODUCCIÓN)
-- ============================================================================

-- Desactivar constraints temporalmente
SET CONSTRAINTS ALL DEFERRED;

-- Limpiar en orden inverso de dependencias
TRUNCATE TABLE appointments CASCADE;
TRUNCATE TABLE schedules CASCADE;
TRUNCATE TABLE services CASCADE;
TRUNCATE TABLE users CASCADE;
TRUNCATE TABLE professionals CASCADE;
TRUNCATE TABLE tenants CASCADE;

-- Limpiar tablas de monitoreo
TRUNCATE TABLE dead_letter_queue CASCADE;
TRUNCATE TABLE validation_metrics CASCADE;
TRUNCATE TABLE idempotency_keys CASCADE;

-- ============================================================================
-- TENANTS (Organizaciones)
-- ============================================================================

INSERT INTO tenants (id, name, slug, timezone, created_at, updated_at) VALUES
('550e8400-e29b-41d4-a716-446655440000', 'Clínica Dental Santiago', 'clinica-dental-santiago', 'America/Santiago', NOW(), NOW()),
('550e8400-e29b-41d4-a716-446655440001', 'Centro Médico Las Condes', 'centro-medico-las-condes', 'America/Santiago', NOW(), NOW());

-- ============================================================================
-- PROFESSIONALS (Profesionales)
-- ============================================================================

INSERT INTO professionals (
    id, 
    tenant_id, 
    name, 
    email, 
    phone,
    specialty,
    google_calendar_id,
    timezone,
    min_notice_hours,
    slot_duration_minutes,
    max_advance_days,
    active,
    created_at, 
    updated_at
) VALUES
-- Professional 1: Dr. Roger Gallegos (con Google Calendar)
(
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    '550e8400-e29b-41d4-a716-446655440000',
    'Dr. Roger Gallegos',
    'dev.n8n.stax@gmail.com',
    '+56912345678',
    'Odontología General',
    'dev.n8n.stax@gmail.com',  -- Google Calendar ID
    'America/Santiago',
    2,    -- 2 horas de aviso mínimo
    30,   -- Slots de 30 minutos
    90,   -- Reservas hasta 90 días adelante
    true,
    NOW(),
    NOW()
),
-- Professional 2: Dra. María González (sin Google Calendar)
(
    '3ffbc9bc-c2f8-46f8-9e78-7da0909fcca5',
    '550e8400-e29b-41d4-a716-446655440000',
    'Dra. María González',
    'maria.gonzalez@clinica.cl',
    '+56987654321',
    'Ortodoncia',
    NULL,  -- Sin Google Calendar
    'America/Santiago',
    4,    -- 4 horas de aviso mínimo
    45,   -- Slots de 45 minutos
    60,   -- Reservas hasta 60 días adelante
    true,
    NOW(),
    NOW()
),
-- Professional 3: Dr. Carlos Pérez (Centro Médico)
(
    '4ffbc9bc-c2f8-46f8-9e78-7da0909fcca6',
    '550e8400-e29b-41d4-a716-446655440001',
    'Dr. Carlos Pérez',
    'carlos.perez@centromedico.cl',
    '+56911223344',
    'Medicina General',
    NULL,
    'America/Santiago',
    1,    -- 1 hora de aviso mínimo
    20,   -- Slots de 20 minutos
    30,   -- Reservas hasta 30 días adelante
    true,
    NOW(),
    NOW()
);

-- ============================================================================
-- USERS (Pacientes/Clientes)
-- ============================================================================

INSERT INTO users (
    id,
    tenant_id,
    professional_id,
    telegram_id,
    name,
    email,
    phone,
    rut,
    active,
    created_at,
    updated_at
) VALUES
-- Usuario 1: Roger (Admin/Testing)
(
    'a1111111-1111-1111-1111-111111111111',
    '550e8400-e29b-41d4-a716-446655440000',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    5391760292,  -- Telegram ID real de Roger
    'Roger Gallegos',
    'roger@example.com',
    '+56912345678',
    '12345678-5',
    true,
    NOW(),
    NOW()
),
-- Usuario 2: Test User 1
(
    'b2222222-2222-2222-2222-222222222222',
    '550e8400-e29b-41d4-a716-446655440000',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    999999999,  -- Telegram ID de prueba
    'Test User 1',
    'test1@example.com',
    '+56987654321',
    '11111111-1',
    true,
    NOW(),
    NOW()
),
-- Usuario 3: Test User 2
(
    'c3333333-3333-3333-3333-333333333333',
    '550e8400-e29b-41d4-a716-446655440000',
    '3ffbc9bc-c2f8-46f8-9e78-7da0909fcca5',
    999999998,
    'Test User 2',
    'test2@example.com',
    '+56911223344',
    '22222222-2',
    true,
    NOW(),
    NOW()
),
-- Usuario 4: Alice (para testing)
(
    'd4444444-4444-4444-4444-444444444444',
    '550e8400-e29b-41d4-a716-446655440000',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    999999997,
    'Alice Test',
    'alice@example.com',
    '+56955667788',
    '33333333-3',
    true,
    NOW(),
    NOW()
);

-- ============================================================================
-- SCHEDULES (Horarios de Atención)
-- ============================================================================

-- Horarios para Dr. Roger Gallegos (Lunes a Viernes)
INSERT INTO schedules (
    id,
    professional_id,
    day_of_week,
    start_time,
    end_time,
    active,
    created_at,
    updated_at
) VALUES
-- Lunes
('a1111111-1111-1111-1111-111111111111', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 1, '09:00', '13:00', true, NOW(), NOW()),
('a1111111-1111-1111-1111-111111111112', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 1, '14:00', '18:00', true, NOW(), NOW()),
-- Martes
('a2222222-2222-2222-2222-222222222221', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 2, '09:00', '13:00', true, NOW(), NOW()),
('a2222222-2222-2222-2222-222222222222', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 2, '14:00', '18:00', true, NOW(), NOW()),
-- Miércoles
('a3333333-3333-3333-3333-333333333331', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 3, '09:00', '13:00', true, NOW(), NOW()),
('a3333333-3333-3333-3333-333333333332', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 3, '14:00', '18:00', true, NOW(), NOW()),
-- Jueves
('a4444444-4444-4444-4444-444444444441', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 4, '09:00', '13:00', true, NOW(), NOW()),
('a4444444-4444-4444-4444-444444444442', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 4, '14:00', '18:00', true, NOW(), NOW()),
-- Viernes
('a5555555-5555-5555-5555-555555555551', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 5, '09:00', '13:00', true, NOW(), NOW()),
('a5555555-5555-5555-5555-555555555552', '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4', 5, '14:00', '17:00', true, NOW(), NOW());

-- Horarios para Dra. María González (Martes, Jueves, Sábado)
INSERT INTO schedules (
    id,
    professional_id,
    day_of_week,
    start_time,
    end_time,
    active,
    created_at,
    updated_at
) VALUES
-- Martes
('aa222222-2222-2222-2222-222222222221', '3ffbc9bc-c2f8-46f8-9e78-7da0909fcca5', 2, '10:00', '14:00', true, NOW(), NOW()),
-- Jueves
('aa444444-4444-4444-4444-444444444441', '3ffbc9bc-c2f8-46f8-9e78-7da0909fcca5', 4, '10:00', '14:00', true, NOW(), NOW()),
-- Sábado
('aa666666-6666-6666-6666-666666666661', '3ffbc9bc-c2f8-46f8-9e78-7da0909fcca5', 6, '09:00', '12:00', true, NOW(), NOW());

-- ============================================================================
-- SERVICES (Servicios Ofrecidos)
-- ============================================================================

INSERT INTO services (
    id,
    professional_id,
    name,
    description,
    duration_minutes,
    price,
    currency,
    active,
    created_at,
    updated_at
) VALUES
-- Servicios Dr. Roger Gallegos
(
    '0833b301-4b02-44f4-92a4-f862575f5f6c',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    'Consulta General',
    'Revisión dental general y diagnóstico',
    30,
    25000,
    'CLP',
    true,
    NOW(),
    NOW()
),
(
    'aaa11111-1111-1111-1111-111111111111',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    'Limpieza Dental',
    'Limpieza profunda y profilaxis',
    60,
    45000,
    'CLP',
    true,
    NOW(),
    NOW()
),
(
    'aaa11111-1111-1111-1111-111111111112',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    'Extracción Simple',
    'Extracción de pieza dental simple',
    45,
    35000,
    'CLP',
    true,
    NOW(),
    NOW()
),
-- Servicios Dra. María González
(
    'aaa22222-2222-2222-2222-222222222221',
    '3ffbc9bc-c2f8-46f8-9e78-7da0909fcca5',
    'Consulta Ortodoncia',
    'Evaluación y plan de tratamiento ortodóntico',
    45,
    30000,
    'CLP',
    true,
    NOW(),
    NOW()
),
(
    'aaa22222-2222-2222-2222-222222222222',
    '3ffbc9bc-c2f8-46f8-9e78-7da0909fcca5',
    'Control Brackets',
    'Control mensual de brackets',
    30,
    20000,
    'CLP',
    true,
    NOW(),
    NOW()
);

-- ============================================================================
-- APPOINTMENTS (Citas de Ejemplo)
-- ============================================================================

-- Citas pasadas (para historial)
INSERT INTO appointments (
    id,
    tenant_id,
    professional_id,
    user_id,
    service_id,
    start_time,
    end_time,
    status,
    google_event_id,
    notes,
    created_at,
    updated_at
) VALUES
(
    'aaa11111-1111-1111-1111-111111111111',
    '550e8400-e29b-41d4-a716-446655440000',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    'a1111111-1111-1111-1111-111111111111',
    '0833b301-4b02-44f4-92a4-f862575f5f6c',
    NOW() - INTERVAL '7 days' + INTERVAL '10 hours',
    NOW() - INTERVAL '7 days' + INTERVAL '10 hours 30 minutes',
    'completed',
    NULL,
    'Cita completada exitosamente',
    NOW() - INTERVAL '7 days',
    NOW() - INTERVAL '7 days'
);

-- Citas futuras (para testing)
INSERT INTO appointments (
    id,
    tenant_id,
    professional_id,
    user_id,
    service_id,
    start_time,
    end_time,
    status,
    google_event_id,
    notes,
    created_at,
    updated_at
) VALUES
-- Mañana a las 10:00
(
    'aaa22222-2222-2222-2222-222222222222',
    '550e8400-e29b-41d4-a716-446655440000',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    'b2222222-2222-2222-2222-222222222222',
    '0833b301-4b02-44f4-92a4-f862575f5f6c',
    (CURRENT_DATE + INTERVAL '1 day' + INTERVAL '10 hours')::timestamp AT TIME ZONE 'America/Santiago',
    (CURRENT_DATE + INTERVAL '1 day' + INTERVAL '10 hours 30 minutes')::timestamp AT TIME ZONE 'America/Santiago',
    'confirmed',
    NULL,
    'Cita de prueba para mañana',
    NOW(),
    NOW()
),
-- Pasado mañana a las 14:00
(
    'aaa33333-3333-3333-3333-333333333333',
    '550e8400-e29b-41d4-a716-446655440000',
    '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4',
    'c3333333-3333-3333-3333-333333333333',
    'aaa11111-1111-1111-1111-111111111111',
    (CURRENT_DATE + INTERVAL '2 days' + INTERVAL '14 hours')::timestamp AT TIME ZONE 'America/Santiago',
    (CURRENT_DATE + INTERVAL '2 days' + INTERVAL '15 hours')::timestamp AT TIME ZONE 'America/Santiago',
    'confirmed',
    NULL,
    'Limpieza dental programada',
    NOW(),
    NOW()
);

-- ============================================================================
-- VERIFICACIÓN DE DATOS
-- ============================================================================

-- Contar registros insertados
DO $$
DECLARE
    v_tenants INTEGER;
    v_professionals INTEGER;
    v_users INTEGER;
    v_schedules INTEGER;
    v_services INTEGER;
    v_appointments INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_tenants FROM tenants;
    SELECT COUNT(*) INTO v_professionals FROM professionals;
    SELECT COUNT(*) INTO v_users FROM users;
    SELECT COUNT(*) INTO v_schedules FROM schedules;
    SELECT COUNT(*) INTO v_services FROM services;
    SELECT COUNT(*) INTO v_appointments FROM appointments;
    
    RAISE NOTICE '============================================';
    RAISE NOTICE 'SEED COMPLETADO EXITOSAMENTE';
    RAISE NOTICE '============================================';
    RAISE NOTICE 'Tenants: %', v_tenants;
    RAISE NOTICE 'Professionals: %', v_professionals;
    RAISE NOTICE 'Users: %', v_users;
    RAISE NOTICE 'Schedules: %', v_schedules;
    RAISE NOTICE 'Services: %', v_services;
    RAISE NOTICE 'Appointments: %', v_appointments;
    RAISE NOTICE '============================================';
END $$;

COMMIT;

-- ============================================================================
-- QUERIES DE VERIFICACIÓN
-- ============================================================================

-- Ver todos los profesionales con sus calendarios
SELECT 
    p.name,
    p.email,
    p.google_calendar_id,
    p.specialty,
    COUNT(s.id) as schedules_count
FROM professionals p
LEFT JOIN schedules s ON p.id = s.professional_id
GROUP BY p.id, p.name, p.email, p.google_calendar_id, p.specialty;

-- Ver todos los usuarios con sus profesionales asignados
SELECT 
    u.name as user_name,
    u.telegram_id,
    u.rut,
    p.name as professional_name
FROM users u
LEFT JOIN professionals p ON u.professional_id = p.id;

-- Ver horarios de Dr. Roger Gallegos
SELECT 
    CASE day_of_week
        WHEN 1 THEN 'Lunes'
        WHEN 2 THEN 'Martes'
        WHEN 3 THEN 'Miércoles'
        WHEN 4 THEN 'Jueves'
        WHEN 5 THEN 'Viernes'
        WHEN 6 THEN 'Sábado'
        WHEN 7 THEN 'Domingo'
    END as dia,
    start_time,
    end_time
FROM schedules
WHERE professional_id = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4'
ORDER BY day_of_week, start_time;

-- Ver citas futuras
SELECT 
    a.start_time,
    a.end_time,
    u.name as patient,
    p.name as professional,
    s.name as service,
    a.status
FROM appointments a
JOIN users u ON a.user_id = u.id
JOIN professionals p ON a.professional_id = p.id
JOIN services s ON a.service_id = s.id
WHERE a.start_time > NOW()
ORDER BY a.start_time;
