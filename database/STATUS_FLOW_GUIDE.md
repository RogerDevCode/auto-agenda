# Flujo de Estados de Citas - Documentación

**Fecha:** 2026-01-12T19:50:01-03:00  
**Objetivo:** Implementar flujo mejorado de estados con métricas

---

## 📊 Estados Disponibles

### Estados Principales

```
PENDING (pendiente)
    ↓
CONFIRMED (confirmada)
    ↓
IN_PROGRESS (en curso)
    ↓
COMPLETED (completada)
```

### Estados Alternativos

```
CANCELLED (cancelada)
RESCHEDULED (reprogramada)
NO_SHOW (no asistió)
```

---

## 🔄 Flujo de Transiciones

### Diagrama de Estados

```mermaid
stateDiagram-v2
    [*] --> PENDING
    
    PENDING --> CONFIRMED: Confirmación
    PENDING --> CANCELLED: Cancelación temprana
    
    CONFIRMED --> IN_PROGRESS: Inicio de cita
    CONFIRMED --> CANCELLED: Cancelación
    CONFIRMED --> RESCHEDULED: Reprogramación
    CONFIRMED --> NO_SHOW: No se presentó
    
    IN_PROGRESS --> COMPLETED: Finalización
    IN_PROGRESS --> CANCELLED: Cancelación urgente
    
    COMPLETED --> [*]
    CANCELLED --> [*]
    RESCHEDULED --> [*]
    NO_SHOW --> [*]
```

### Transiciones Permitidas

| Desde | Hacia | Descripción |
|:------|:------|:------------|
| PENDING | CONFIRMED | Paciente confirma cita |
| PENDING | CANCELLED | Cancelación antes de confirmar |
| CONFIRMED | IN_PROGRESS | Profesional inicia atención |
| CONFIRMED | CANCELLED | Cancelación confirmada |
| CONFIRMED | RESCHEDULED | Cambio de fecha/hora |
| CONFIRMED | NO_SHOW | Paciente no se presentó |
| IN_PROGRESS | COMPLETED | Atención finalizada |
| IN_PROGRESS | CANCELLED | Cancelación durante atención |
| COMPLETED | CANCELLED | Corrección administrativa |

---

## 🛠️ Uso de la API

### Cambiar Estado de Cita

```sql
-- Sintaxis
SELECT * FROM change_appointment_status(
    p_appointment_id UUID,
    p_new_status VARCHAR(20),
    p_changed_by VARCHAR(100) DEFAULT NULL,
    p_reason TEXT DEFAULT NULL,
    p_metadata JSONB DEFAULT NULL
);

-- Ejemplo: Confirmar cita
SELECT * FROM change_appointment_status(
    'apt22222-2222-2222-2222-222222222222',
    'confirmed',
    'SYSTEM',
    'Auto-confirmed via Telegram'
);

-- Ejemplo: Marcar como no-show
SELECT * FROM change_appointment_status(
    'apt22222-2222-2222-2222-222222222222',
    'no_show',
    'ADMIN',
    'Patient did not arrive'
);

-- Ejemplo: Cancelar con razón
SELECT * FROM change_appointment_status(
    'apt22222-2222-2222-2222-222222222222',
    'cancelled',
    'USER',
    'Conflicto de horario',
    '{"telegram_id": 5391760292}'::jsonb
);
```

### Respuesta

```json
{
    "success": true,
    "message": "Status updated successfully",
    "old_status": "pending",
    "new_status": "confirmed"
}
```

---

## 📈 Métricas Disponibles

### 1. Métricas Generales

```sql
SELECT * FROM appointment_metrics
WHERE date >= CURRENT_DATE - INTERVAL '30 days'
ORDER BY date DESC;
```

**Columnas:**

- `date` - Fecha
- `total_appointments` - Total de citas
- `pending_count` - Pendientes
- `confirmed_count` - Confirmadas
- `completed_count` - Completadas
- `cancelled_count` - Canceladas
- `rescheduled_count` - Reprogramadas
- `no_show_count` - No asistieron
- `cancellation_rate` - Tasa de cancelación (%)
- `no_show_rate` - Tasa de no-show (%)
- `completion_rate` - Tasa de completación (%)

### 2. Métricas por Profesional

```sql
SELECT * FROM professional_metrics
ORDER BY no_show_rate DESC;
```

**Columnas:**

- `professional_id`
- `professional_name`
- `total_appointments`
- `completed_count`
- `cancelled_count`
- `no_show_count`
- `cancellation_rate` (%)
- `no_show_rate` (%)
- `completion_rate` (%)

### 3. Tiempos Promedio

```sql
SELECT * FROM appointment_duration_metrics;
```

**Columnas:**

- `avg_minutes_to_confirm` - Tiempo promedio hasta confirmación
- `avg_minutes_confirmed_to_start` - Tiempo entre confirmación e inicio
- `avg_minutes_in_progress` - Duración promedio de atención
- `avg_total_minutes` - Tiempo total promedio

---

## 🤖 Automatización

### Marcar No-Shows Automáticamente

```sql
-- Ejecutar cada hora (vía cron o n8n)
SELECT * FROM mark_no_shows();
```

**Qué hace:**

- Busca citas en estado `confirmed`
- Que pasaron hace más de 30 minutos
- Las marca como `no_show`
- Retorna lista de citas marcadas

**Integración con n8n:**

```javascript
// En workflow de monitoreo
const noShows = await $('Postgres: Mark No Shows').all();

if (noShows.length > 0) {
    // Enviar notificación a admin
    // Actualizar métricas
}
```

---

## 📊 Historial de Cambios

### Ver Historial de una Cita

```sql
SELECT 
    from_status,
    to_status,
    changed_by,
    reason,
    created_at
FROM appointment_status_history
WHERE appointment_id = 'apt-id-here'
ORDER BY created_at DESC;
```

### Ver Todos los Cambios Recientes

```sql
SELECT 
    a.id,
    u.name as patient,
    p.name as professional,
    h.from_status,
    h.to_status,
    h.changed_by,
    h.created_at
FROM appointment_status_history h
JOIN appointments a ON h.appointment_id = a.id
JOIN users u ON a.user_id = u.id
JOIN professionals p ON a.professional_id = p.id
WHERE h.created_at >= NOW() - INTERVAL '24 hours'
ORDER BY h.created_at DESC;
```

---

## 🔧 Integración con Workflows

### Workflow 04 (Booking Transaction)

**Al crear cita:**

```javascript
// Status inicial
{
    status: 'pending',  // Siempre empieza como pending
    created_at: NOW()
}
```

**Al confirmar (callback de Telegram):**

```sql
SELECT * FROM change_appointment_status(
    $json.appointment_id,
    'confirmed',
    'TELEGRAM_BOT',
    'Confirmed via Telegram callback'
);
```

### Workflow 07 (Monitoring)

**Chequeo de no-shows:**

```javascript
// Ejecutar cada hora
const noShows = await executeQuery(`
    SELECT * FROM mark_no_shows()
`);

if (noShows.length > 0) {
    // Enviar alerta
    await sendTelegramMessage({
        chat_id: ADMIN_ID,
        text: `⚠️ ${noShows.length} no-shows detectados`
    });
}
```

**Métricas diarias:**

```javascript
const metrics = await executeQuery(`
    SELECT * FROM appointment_metrics
    WHERE date = CURRENT_DATE
`);

// Enviar reporte
```

---

## 📝 Campos Adicionales

### Timestamps de Transiciones

```sql
confirmed_at        -- Cuándo se confirmó
started_at          -- Cuándo empezó la atención
completed_at        -- Cuándo terminó
cancelled_at        -- Cuándo se canceló
rescheduled_at      -- Cuándo se reprogramó
no_show_at          -- Cuándo se marcó como no-show
```

### Metadata

```sql
cancellation_reason              -- Razón de cancelación/reprogramación
rescheduled_to_appointment_id    -- ID de nueva cita (si reprogramada)
last_status_changed_by           -- Quién hizo el último cambio
last_status_changed_at           -- Cuándo fue el último cambio
```

---

## 🚀 Deployment

### 1. Ejecutar Migración

```bash
psql "$DB_URL" -f database/status_flow_enhancement.sql
```

### 2. Verificar

```sql
-- Ver constraint actualizado
SELECT conname, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conname = 'chk_appointments_status';

-- Ver tabla de historial
SELECT COUNT(*) FROM appointment_status_history;

-- Ver vistas
SELECT * FROM appointment_metrics LIMIT 1;
```

### 3. Actualizar Workflows

- **Workflow 04:** Usar `change_appointment_status()` en lugar de UPDATE directo
- **Workflow 07:** Agregar job para `mark_no_shows()`

---

## 📊 Ejemplos de Queries Útiles

### Tasa de No-Show por Día de la Semana

```sql
SELECT 
    TO_CHAR(start_time, 'Day') as day_of_week,
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE status = 'no_show') as no_shows,
    ROUND(COUNT(*) FILTER (WHERE status = 'no_show')::NUMERIC / COUNT(*) * 100, 2) as no_show_rate
FROM appointments
WHERE start_time >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY TO_CHAR(start_time, 'Day'), EXTRACT(DOW FROM start_time)
ORDER BY EXTRACT(DOW FROM start_time);
```

### Pacientes con Más No-Shows

```sql
SELECT 
    u.name,
    u.telegram_id,
    COUNT(*) FILTER (WHERE a.status = 'no_show') as no_show_count,
    COUNT(*) as total_appointments
FROM users u
JOIN appointments a ON u.id = a.user_id
GROUP BY u.id, u.name, u.telegram_id
HAVING COUNT(*) FILTER (WHERE a.status = 'no_show') > 0
ORDER BY no_show_count DESC;
```

### Horarios con Más Cancelaciones

```sql
SELECT 
    EXTRACT(HOUR FROM start_time) as hour,
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE status = 'cancelled') as cancelled,
    ROUND(COUNT(*) FILTER (WHERE status = 'cancelled')::NUMERIC / COUNT(*) * 100, 2) as cancel_rate
FROM appointments
WHERE start_time >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY EXTRACT(HOUR FROM start_time)
ORDER BY cancel_rate DESC;
```

---

**Migración Completa**  
**Siguiente:** Actualizar workflows para usar nuevo flujo
