# Cómo Cargar Workflows a n8n

**Fecha:** 2026-01-12T18:35:41-03:00  
**Objetivo:** Importar 7 workflows a n8n

---

## Opción 1: n8n UI (Recomendado) 🖱️

### Para Workflows NUEVOS (06, 07)

1. **Abrir n8n:**

   ```
   http://localhost:5678
   ```

2. **Importar workflow:**
   - Click en "Workflows" (menú izquierdo)
   - Click en "+" o "Add workflow"
   - Click en "Import from File"
   - Seleccionar archivo:
     - `06_Health_Check.json`
     - `07_Defensive_Monitoring.json`
   - Click "Import"
   - Click "Save"
   - Click "Activate" (toggle en esquina superior derecha)

### Para Workflows EXISTENTES (01, 02, 03, 04, 99)

**Opción A: Sobrescribir (Recomendado)**

1. Buscar workflow existente en lista
2. Abrir workflow
3. Click en "..." (menú)
4. "Delete workflow"
5. Confirmar
6. Importar nuevo (seguir pasos de arriba)

**Opción B: Actualizar manualmente**

1. Abrir workflow existente
2. Copiar JSON del archivo
3. Click en "..." → "Import from URL or File"
4. Pegar JSON
5. Save

---

## Opción 2: n8n CLI 💻

### Prerequisitos

```bash
# Verificar que n8n CLI está disponible
n8n --version
```

### Importar Workflows

```bash
# Navegar a directorio
cd /home/manager/Sync/N8N\ Projects/AutoAgenda/workflows

# Importar workflows NUEVOS
n8n import:workflow --input=06_Health_Check.json --separate
n8n import:workflow --input=07_Defensive_Monitoring.json --separate

# Importar workflows ACTUALIZADOS (sobrescribe existentes)
n8n import:workflow --input=01_Telegram_Gateway.json --separate
n8n import:workflow --input=02_Security_Firewall.json --separate
n8n import:workflow --input=03_Availability_Engine.json --separate
n8n import:workflow --input=04_Booking_Transaction.json --separate
n8n import:workflow --input=99_Keep_Alive.json --separate

# Activar todos los workflows
n8n workflow:activate --all
```

---

## Opción 3: API REST 🔌

### Usando cURL

```bash
# Variables
N8N_URL="http://localhost:5678"
API_KEY="tu_api_key_aqui"  # Si tienes API key configurada

# Importar workflow
curl -X POST "$N8N_URL/api/v1/workflows" \
  -H "Content-Type: application/json" \
  -H "X-N8N-API-KEY: $API_KEY" \
  -d @06_Health_Check.json
```

---

## Verificación Post-Importación ✅

### 1. Verificar que todos están importados

```bash
# En n8n UI
Workflows → Ver lista
Esperado: 7 workflows

# O via CLI
n8n list:workflow
```

### 2. Verificar credenciales

Para cada workflow, verificar:

- **Postgres:** `AutoAgenda Postgres`
- **Telegram:** `Telegram Bot AutoAgenda`
- **Google Calendar:** (si aplica)

### 3. Activar workflows

```bash
# UI: Toggle "Active" en cada workflow
# CLI:
n8n workflow:activate --all
```

### 4. Test rápido

```bash
# Health Check
curl http://localhost:5678/webhook/health

# Gateway
curl -X POST http://localhost:5678/webhook/telegram \
  -d '{"message":{"from":{"id":123},"text":"test"}}'
```

---

## Troubleshooting 🔧

### Error: "Workflow already exists"

**Solución:** Eliminar workflow existente primero o usar `--separate` flag

### Error: "Invalid JSON"

**Solución:** Validar JSON antes de importar

```bash
python3 -m json.tool workflow.json
```

### Error: "Missing credentials"

**Solución:** Configurar credenciales en Settings → Credentials

### Workflows no se activan

**Solución:** Verificar que n8n tiene permisos y está corriendo

---

## Checklist de Importación

- [ ] Workflow 01 (Gateway) - Importado y Activo
- [ ] Workflow 02 (Firewall) - Importado y Activo
- [ ] Workflow 03 (Availability) - Importado y Activo
- [ ] Workflow 04 (Booking) - Importado y Activo
- [ ] Workflow 06 (Health Check) - Importado y Activo ⭐ NUEVO
- [ ] Workflow 07 (Monitoring) - Importado y Activo ⭐ NUEVO
- [ ] Workflow 99 (Keep Alive) - Importado y Activo
- [ ] Credenciales configuradas
- [ ] Todos activados
- [ ] Health check funciona
- [ ] Gateway responde

---

**Tiempo estimado:** 15-20 minutos  
**Siguiente paso:** Ejecutar migraciones SQL (ver `deployment_guide.md`)
