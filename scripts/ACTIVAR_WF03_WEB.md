# Activar WF 03 - Versión Web n8n

## 🔧 Método 1: Desde Lista de Workflows

1. Ve a la **página principal de n8n**: `https://n8n.stax.ink/workflows`
2. Busca el workflow **"03_Availability_Engine"** en la lista
3. Verás un **switch/toggle** a la derecha del nombre
4. **Actívalo** (debe ponerse verde/azul)

## 🔧 Método 2: Desde el Menú del Workflow

Si estás dentro del workflow:

1. Haz clic en el **menú "..." (tres puntos)** arriba a la derecha
2. Busca la opción **"Activate"** o **"Active"**
3. Haz clic para activar

## 🔧 Método 3: Cambiar el Webhook a Modo Producción

Si ninguno funciona, necesitamos modificar el nodo Webhook:

1. Haz clic en el nodo **"Webhook: Availability Production"** (el primero, rojo)
2. En el panel derecho, busca la sección **"Webhook URLs"**
3. Cambia de **"Test URL"** a **"Production URL"**
4. Guarda el workflow (Ctrl+S o botón Save)

## 🔧 Método 4: Vía JSON (Última Opción)

Si nada funciona, puedo crear un script que active el workflow vía API de n8n.

---

## 📸 ¿Puedes enviar screenshot de

1. La **lista de workflows** (`https://n8n.stax.ink/workflows`)
2. O el **menú "..."** del workflow actual

Así veo exactamente qué opciones tienes disponibles.

---

## 🎯 Mientras Tanto: Test Manual

Puedes probar manualmente con curl:

```bash
curl -X POST https://n8n.stax.ink/webhook/availability \
  -H "Content-Type: application/json" \
  -d '{
    "professional_id": "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4",
    "start_date": "2026-01-14",
    "end_date": "2026-01-14"
  }'
```

Si esto funciona, significa que el webhook está activo y el problema es otro.
