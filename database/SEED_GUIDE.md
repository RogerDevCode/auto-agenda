# Guía de Seeding - Base de Datos AutoAgenda

**Fecha:** 2026-01-12T19:38:09-03:00  
**Objetivo:** Sembrar base de datos con datos de prueba completos

---

## 📋 Contenido del Seed

El script `seed_master.sql` incluye:

### 1. **Tenants (2)**

- Clínica Dental Santiago
- Centro Médico Las Condes

### 2. **Professionals (3)**

- **Dr. Roger Gallegos** ⭐
  - Email: `dev.n8n.stax@gmail.com`
  - Google Calendar: `dev.n8n.stax@gmail.com`
  - Horario: Lunes a Viernes, 9:00-13:00 y 14:00-18:00
  - Slots: 30 minutos
  
- **Dra. María González**
  - Sin Google Calendar
  - Horario: Martes, Jueves, Sábado
  - Slots: 45 minutos

- **Dr. Carlos Pérez**
  - Centro Médico Las Condes
  - Slots: 20 minutos

### 3. **Users (4)**

- **Roger Gallegos** - Telegram ID: `5391760292` (real)
- **Test User 1** - Telegram ID: `999999999`
- **Test User 2** - Telegram ID: `999999998`
- **Alice Test** - Telegram ID: `999999997`

### 4. **Schedules (13)**

- Dr. Roger: 10 bloques horarios (L-V)
- Dra. María: 3 bloques horarios (M, J, S)

### 5. **Services (5)**

- Consulta General - 30 min - $25,000
- Limpieza Dental - 60 min - $45,000
- Extracción Simple - 45 min - $35,000
- Consulta Ortodoncia - 45 min - $30,000
- Control Brackets - 30 min - $20,000

### 6. **Appointments (3)**

- 1 cita pasada (completada)
- 2 citas futuras (confirmadas)

---

## 🚀 Cómo Ejecutar

### Opción 1: psql CLI

```bash
# Conectar a Supabase
psql "postgresql://postgres:[PASSWORD]@[HOST]:5432/postgres"

# Ejecutar seed
\i /home/manager/Sync/N8N\ Projects/AutoAgenda/database/seed_master.sql
```

### Opción 2: Supabase Dashboard

1. Ir a <https://app.supabase.com>
2. SQL Editor → New Query
3. Copiar contenido de `seed_master.sql`
4. Run

### Opción 3: Script Bash

```bash
#!/bin/bash
DB_URL="postgresql://postgres:[PASSWORD]@[HOST]:5432/postgres"

echo "🌱 Sembrando base de datos..."
psql "$DB_URL" -f database/seed_master.sql

if [ $? -eq 0 ]; then
    echo "✅ Seed completado exitosamente"
else
    echo "❌ Error en seed"
    exit 1
fi
```

---

## ⚠️ IMPORTANTE - Google Calendar

### Configuración Requerida

El profesional **Dr. Roger Gallegos** está configurado con:

- **Email:** `dev.n8n.stax@gmail.com`
- **Google Calendar ID:** `dev.n8n.stax@gmail.com`

### Pasos para Configurar Google Calendar en n8n

1. **Crear Credencial de Google Calendar:**

   ```
   n8n UI → Settings → Credentials → Add Credential
   → Google Calendar OAuth2
   ```

2. **Autorizar Cuenta:**
   - Usar cuenta: `dev.n8n.stax@gmail.com`
   - Autorizar permisos de calendario

3. **Verificar en Workflows:**
   - Workflow 03 (Availability): Nodo "Google Calendar: Get Busy Times"
   - Workflow 04 (Booking): Nodo "Google Calendar: Create Event"
   - Ambos deben usar credencial de `dev.n8n.stax@gmail.com`

4. **Test de Conexión:**

   ```bash
   # En n8n, ejecutar manualmente nodo de GCal
   # Debe retornar eventos del calendario
   ```

---

## ✅ Verificación Post-Seed

### 1. Verificar Conteos

```sql
-- Debe retornar:
-- Tenants: 2
-- Professionals: 3
-- Users: 4
-- Schedules: 13
-- Services: 5
-- Appointments: 3

SELECT 
    (SELECT COUNT(*) FROM tenants) as tenants,
    (SELECT COUNT(*) FROM professionals) as professionals,
    (SELECT COUNT(*) FROM users) as users,
    (SELECT COUNT(*) FROM schedules) as schedules,
    (SELECT COUNT(*) FROM services) as services,
    (SELECT COUNT(*) FROM appointments) as appointments;
```

### 2. Verificar Dr. Roger Gallegos

```sql
SELECT 
    name,
    email,
    google_calendar_id,
    timezone,
    slot_duration_minutes
FROM professionals
WHERE email = 'dev.n8n.stax@gmail.com';

-- Esperado:
-- name: Dr. Roger Gallegos
-- email: dev.n8n.stax@gmail.com
-- google_calendar_id: dev.n8n.stax@gmail.com
-- timezone: America/Santiago
-- slot_duration_minutes: 30
```

### 3. Verificar Horarios

```sql
SELECT 
    CASE day_of_week
        WHEN 1 THEN 'Lunes'
        WHEN 2 THEN 'Martes'
        WHEN 3 THEN 'Miércoles'
        WHEN 4 THEN 'Jueves'
        WHEN 5 THEN 'Viernes'
    END as dia,
    start_time,
    end_time
FROM schedules
WHERE professional_id = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4'
ORDER BY day_of_week, start_time;

-- Esperado: 10 rows (L-V, mañana y tarde)
```

### 4. Verificar Usuario Roger

```sql
SELECT 
    name,
    telegram_id,
    email,
    rut
FROM users
WHERE telegram_id = 5391760292;

-- Esperado:
-- name: Roger Gallegos
-- telegram_id: 5391760292
-- email: roger@example.com
-- rut: 12345678-5
```

---

## 🧪 Testing con Datos Sembrados

### Test 1: Availability Query

```bash
# Obtener slots disponibles para mañana
curl -X POST http://localhost:5678/webhook-test/availability \
  -H "Content-Type: application/json" \
  -d '{
    "professional_id": "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4",
    "telegram_id": 5391760292,
    "start_date": "2026-01-13",
    "end_date": "2026-01-13"
  }'

# Esperado: Array con slots disponibles
```

### Test 2: Booking

```bash
# Crear cita para Roger
curl -X POST http://localhost:5678/webhook-test/booking \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "a1111111-1111-1111-1111-111111111111",
    "professional_id": "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4",
    "service_id": "0833b301-4b02-44f4-92a4-f862575f5f6c",
    "start_time": "2026-01-13T10:00:00-03:00",
    "end_time": "2026-01-13T10:30:00-03:00"
  }'

# Esperado: Cita creada + evento en Google Calendar
```

### Test 3: Telegram Gateway

```bash
# Simular mensaje de Telegram de Roger
curl -X POST http://localhost:5678/webhook/telegram \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "from": {"id": 5391760292, "first_name": "Roger"},
      "chat": {"id": 5391760292},
      "text": "/manana"
    }
  }'

# Esperado: Respuesta con slots disponibles
```

---

## 🔄 Re-Seed (Limpiar y Volver a Sembrar)

Si necesitas limpiar y volver a sembrar:

```bash
# El script ya incluye TRUNCATE al inicio
# Solo ejecutar nuevamente:
psql "$DB_URL" -f database/seed_master.sql
```

**⚠️ ADVERTENCIA:** Esto eliminará TODOS los datos existentes.

---

## 📊 Datos de Prueba Útiles

### IDs Importantes

```javascript
// Professional ID (Dr. Roger)
const PROFESSIONAL_ID = '2eebc9bc-c2f8-46f8-9e78-7da0909fcca4';

// User ID (Roger)
const USER_ID = 'a1111111-1111-1111-1111-111111111111';

// Service ID (Consulta General)
const SERVICE_ID = '0833b301-4b02-44f4-92a4-f862575f5f6c';

// Telegram IDs
const TELEGRAM_ROGER = 5391760292;
const TELEGRAM_TEST1 = 999999999;
const TELEGRAM_TEST2 = 999999998;
const TELEGRAM_ALICE = 999999997;
```

### RUTs de Prueba

```
Roger: 12345678-5 (válido)
Test1: 11111111-1 (válido)
Test2: 22222222-2 (válido)
Alice: 33333333-3 (válido)
```

---

## 🎯 Próximos Pasos

1. ✅ Ejecutar `seed_master.sql`
2. ✅ Verificar datos con queries de verificación
3. ✅ Configurar Google Calendar en n8n
4. ✅ Cargar workflows a n8n
5. ✅ Ejecutar tests con datos sembrados

---

**Tiempo Estimado:** 10-15 minutos  
**Prerequisitos:** Migraciones SQL ejecutadas (ver `ORDEN_EJECUCION.md`)
