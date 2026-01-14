# WF 03 - Configuración Correcta

## ✅ Configuración que Funciona

### Workflow Mode

- **Modo:** Test Mode (con `webhookId: "availability-final"`)
- **URL:** `http://localhost:5678/webhook-test/availability`
- **Activación:** Manual ("Execute Workflow" en n8n)
- **Duración:** ~2 minutos activo

### Payload Requerido

```json
{
  "professional_id": "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4",
  "telegram_id": 5391760292,
  "start_date": "2026-01-14",
  "end_date": "2026-01-14"
}
```

**⚠️ IMPORTANTE:** `telegram_id` es **obligatorio**, no opcional.

### Respuesta Esperada

```json
{
  "status": "SUCCESS",
  "slots": [
    {
      "time": "09:00",
      "date": "2026-01-14",
      "start": "2026-01-14T09:00:00-03:00"
    }
  ],
  "count": 10,
  "debug_busy": 2
}
```

---

## 🧪 Cómo Ejecutar Tests

### Paso 1: Activar Workflow

1. Abre `http://localhost:5678`
2. Abre workflow `03_Availability_Engine`
3. Click en **"Execute Workflow"** (botón naranja abajo)
4. Espera mensaje "Waiting for trigger event"

### Paso 2: Ejecutar Test (dentro de 2 minutos)

```bash
cd /home/manager/Sync/N8N\ Projects/AutoAgenda
source test_venv/bin/activate
python3 scripts/test_wf03_corrected.py
```

O el script original que funciona:

```bash
python3 scripts/test_gcal_sync.py
```

---

## 📋 Scripts Disponibles

| Script | Propósito | Estado |
|--------|-----------|--------|
| `test_wf03_corrected.py` | Test completo con validaciones | ✅ Actualizado |
| `test_gcal_sync.py` | Script original que funciona | ✅ Funciona |
| `test_wf03_basic.py` | Test básico | ❌ Deprecated (URL incorrecta) |
| `test_wf03_e2e_gcal.py` | Test E2E complejo | ❌ Deprecated (configuración incorrecta) |

---

## 🔍 Errores Comunes y Soluciones

### Error 404: Webhook not registered

**Causa:** Workflow no está en modo "Execute" o ya expiró (>2 min)

**Solución:**

1. Haz clic en "Execute Workflow" en n8n
2. Ejecuta el test inmediatamente

### Error 500: Error in workflow

**Causa:** Algún nodo del workflow falló

**Solución:**

1. Ve a n8n → Executions
2. Abre la ejecución fallida
3. Identifica el nodo en rojo
4. Revisa el error (probablemente credenciales o datos)

### Error: Connection refused

**Causa:** n8n no está corriendo

**Solución:**

```bash
docker ps | grep n8n
# Si no aparece, iniciar n8n
docker-compose up -d
```

---

## 📊 Estructura del Workflow

```
Webhook (test mode, webhookId: "availability-final")
  ↓
Normalize (extrae body.professional_id, body.telegram_id, etc.)
  ↓
Get Config (Postgres: SELECT professional + schedules)
  ↓
Consolidate (agrupa schedules en array)
  ↓
├─→ GCal HTTP (GET eventos de Google Calendar)
└─→ DB Busy (SELECT appointments confirmadas)
  ↓
Merge (combina GCal + DB)
  ↓
Calculate (calcula slots con Luxon, maneja null, DST)
```

---

## 🎯 Próximos Tests Recomendados

### Test 1: Conflicto con Google Calendar

1. Crea un evento en `dev.n8n.stax@gmail.com` para mañana 10:00-11:00
2. Ejecuta el test
3. Verifica que el slot 10:00 NO aparezca en disponibles
4. Verifica que `debug_busy >= 1`

### Test 2: Min Notice (2 horas)

1. Ejecuta test para **hoy** (no mañana)
2. Verifica que solo aparezcan slots > 2 horas desde ahora
3. Ejemplo: Si son las 15:00, solo slots desde 17:00+

### Test 3: Sin Schedules

1. Usa un `professional_id` sin schedules configurados
2. Verifica que retorne `count: 0` y `slots: []`

### Test 4: Professional Inexistente

1. Usa un UUID aleatorio como `professional_id`
2. Verifica manejo de error apropiado

---

## 📝 Notas de Implementación

### Cambios Realizados al Workflow

1. **Nodos renombrados** para simplicidad:
   - `Webhook: Availability Production` → `Webhook`
   - `Code: Normalize` → `Normalize`
   - `Postgres: Get Config` → `Get Config`
   - etc.

2. **Google Calendar:** Cambiado de nodo nativo a HTTP Request
   - Más control sobre la respuesta
   - Mejor manejo de errores

3. **Calculate node:** Reescrito con defensive programming
   - Manejo de null/undefined
   - Validación de tipos
   - Try-catch completo
   - Límites de iteración

### Credenciales Requeridas

- **Postgres:** `qH1L0vQH5JsbGTeR` (Supabase)
- **Google Calendar OAuth2:** `XqQSt3whzQJtRNhO`

---

## ✅ Checklist de Validación

- [x] Workflow funciona en modo test
- [x] Payload incluye `telegram_id`
- [x] URL usa `localhost:5678/webhook-test`
- [x] Scripts actualizados con configuración correcta
- [x] Documentación completa
- [x] Walkthrough con lecciones aprendidas

---

**Última actualización:** 2026-01-13 18:15  
**Estado:** ✅ Configuración validada y documentada
