# SOLUCIÓN SIMPLE - Sincronizar Workflow

## El Problema

El workflow en n8n está en **modo test** ("Waiting for trigger event").

Cuando haces clic en "Execute Workflow", solo escucha por unos segundos.

El test llega tarde y el webhook ya no está escuchando.

## La Solución

### Opción 1: Re-importar el Workflow (RECOMENDADO)

1. En n8n, **elimina** el workflow actual `03_Availability_Engine`
2. Haz clic en **"Import from File"**
3. Selecciona: `/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json`
4. El workflow se importará en **modo producción** (siempre activo)
5. **NO hagas clic en "Execute Workflow"** - ya está activo permanentemente

### Opción 2: Ejecutar Test Inmediatamente

Si quieres probar con el workflow actual:

1. Abre **DOS terminales**
2. En Terminal 1, deja listo el comando:

   ```bash
   cd /home/manager/Sync/N8N\ Projects/AutoAgenda
   source test_venv/bin/activate
   python3 scripts/test_wf03_basic.py
   ```

3. En n8n, haz clic en **"Execute Workflow"**
4. **INMEDIATAMENTE** ejecuta el comando en Terminal 1 (Enter)

Tienes ~5 segundos antes de que el webhook se desactive.

## Verificar que Funciona

Después de re-importar (Opción 1), ejecuta:

```bash
curl -X POST https://n8n.stax.ink/webhook/availability \
  -H "Content-Type: application/json" \
  -d '{"professional_id":"2eebc9bc-c2f8-46f8-9e78-7da0909fcca4","start_date":"2026-01-14","end_date":"2026-01-14"}'
```

**Si ves JSON con `"status": "SUCCESS"`** → ¡Funcionó!

**Si ves `404 Not Found`** → Workflow no está activo

---

**Recomendación:** Usa Opción 1 (re-importar) para tener el webhook siempre activo.
