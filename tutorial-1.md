# Tutorial 1: Arquitectura del Gateway ("Grand Central Terminal")

> **Nivel:** Arquitecto de Software
> **Objetivo:** Dominar la ingesta de eventos, normalización de payloads y enrutamiento inteligente en n8n.

Bienvenido al "Lobby" de AutoAgenda. Aquí no estamos construyendo un simple bot; estamos diseñando un **Router de Eventos de Alta Concurrencia**. El workflow `01_Telegram_Gateway` es el componente más crítico del sistema: si este falla, nadie entra.

## 1. Filosofía Arquitectónica: The Gateway Pattern

En sistemas distribuidos (como n8n + Microservicios), el patrón Gateway desacopla la **Ingesta** del **Procesamiento**.

*   **Sin Gateway (Anti-patrón):** Cada lógica de negocio (Reservar, Cancelar, Soporte) escucha su propio Webhook. Resultado: Caos de URLs y lógica duplicada.
*   **Con Gateway (AutoAgenda):** Un único punto de entrada (`/webhook/telegram`) recibe todo, normaliza la data, autentica y enruta.

### 🧠 Gestión de Estado e Idempotencia en n8n
n8n es inherentemente **stateless** (sin estado) entre ejecuciones.
1.  **El Contexto:** El estado viaja *con* el mensaje. Cada nodo enriquece el objeto JSON (`$json`).
2.  **Idempotencia:** Telegram reintenta enviar el mensaje si no recibe un `200 OK` en segundos.
    *   *Configuración Crítica:* Nuestro Webhook debe responder rápido. Si la lógica posterior es lenta, el Gateway debe responder `200 OK` inmediatamente y delegar el trabajo pesado (en versiones futuras usaremos colas RabbitMQ/Redis, por ahora confiamos en la velocidad de ejecución de n8n).

---

## 2. Anatomía del Flujo: Disección Nodo a Nodo

A continuación, la autopsia técnica de cada componente del `01_Telegram_Gateway`.

### 🟢 Nodo 1: El Receptor (`Telegram Webhook`)
**Rol:** Listener HTTP(S).
*   **Tipo:** `n8n-nodes-base.webhook`
*   **Método:** `POST`
*   **Path:** `webhook/telegram`
*   **Autenticación:** Ninguna (Pública). *Seguridad delegada al Firewall.*

**🔍 Análisis de Payload (Datos de Entrada):**
Telegram nos envía estructuras JSON mutantes.
*   *Caso A (Texto):* El usuario escribe "Hola". El payload está en `body.message.text`.
*   *Caso B (Botón):* El usuario toca "Reservar". El payload está en `body.callback_query.data`.

**Ejemplo de JSON Crudo (Entrada):**
```json
{
  "body": {
    "update_id": 998877,
    "message": {
      "message_id": 123,
      "from": { "id": 55667788, "first_name": "Carlos" },
      "text": "/start",
      "date": 1704500000
    }
  }
}
```

### 🟡 Nodo 2: El Normalizador (`Set: Pre-Firewall`)
**Rol:** Adapter Pattern. Convierte el caos de Telegram en un contrato interno estandarizado.

**Configuración (Expressions):**
Usamos *Optional Chaining* (`?.`) y lógica OR (`||`) para unificar identidades.

| Variable Interna | Expresión JavaScript (JEXL) | Propósito |
| :--- | :--- | :--- |
| `telegram_id` | `{{ $json.body.message?.from?.id || $json.body.callback_query?.from?.id }}` | ID único universal. |
| `raw_body` | `{{ JSON.stringify($json.body) }}` | Preservamos el original para debug. |
| `text_content` | `{{ $json.body.message?.text || '' }}` | **Crucial:** Extraemos el texto para que el Firewall busque RUTs. |

**Resultado Esperado (Output Normalizado):**
```json
{
  "telegram_id": 55667788,
  "raw_body": "{...}",
  "text_content": "/start"
}
```

### 🛡️ Nodo 3: La Aduana (`Exec: Firewall`)
**Rol:** Middleware de Seguridad Síncrono.
*   **Acción:** Invoca el workflow `02_Security_Firewall`.
*   **Data Flow:** Pasa todo el contexto actual -> Espera ejecución -> Recibe resultado.
*   **Contrato de Salida:** Debe retornar `{ security_status: "PASSED" | "REJECTED" }`.

### 🔀 Nodo 4: El Juez (`If: Allowed?`)
**Rol:** Binary Gatekeeper.
*   **Condición:** `$json.security_status == "PASSED"`
*   **Camino False:** Deriva a `Reply: Access Denied` (Fin del flujo).
*   **Camino True:** Permite el paso al Router.

### 🚦 Nodo 5: El Enrutador (`Router: Type`)
**Rol:** Switch de Intención.
*   **Lógica:** Determina si procesamos un comando de texto o una interacción de UI.
*   **Expresión:** 
    ```javascript
    {{ JSON.parse($node['Set: Pre-Firewall'].json.raw_body).message ? 'text' : 'callback' }}
    ```
*   **Output 0 (Text):** Va a `Set: Text Context`. Limpia el texto para NLP o comandos simples.
*   **Output 1 (Callback):** Va a `Set: Callback Context`. Extrae la metadata del botón (`action_data`).

---

## 3. Protocolo de Pruebas (Quality Assurance)

Como Arquitecto, no "esperas" que funcione. Lo pruebas hasta que rompe.

### 🧪 Test 1: Ingesta de Mensaje de Texto (Happy Path)
**Objetivo:** Verificar normalización y paso por firewall.
**Comando (cURL simulando Telegram):**
```bash
curl -X POST https://https://n8n.stax.ink/webhook-test/webhook/telegram \
     -H "Content-Type: application/json" \
     -d 
        {
          "update_id": 1001,
          "message": {
            "message_id": 50,
            "from": { "id": 999999999, "first_name": "TestUser" },
            "text": "12.345.678-9",
            "date": 1672531200
          }
        }
```
**Resultado Esperado:**
1.  El Firewall detecta el RUT válido.
2.  El Router clasifica como 'text'.
3.  El nodo final contiene `text_content: "12.345.678-9"`.

### 🧪 Test 2: Simulación de Ataque (Security Path)
**Objetivo:** Verificar que el Gateway rechace tráfico tóxico.
1.  Ejecuta el script de Python del Tutorial 2 para bloquear al usuario `999999999`.
2.  Envía el mismo cURL anterior.
3.  **Resultado Esperado:**
    *   El flujo se desvía en el nodo `If: Allowed?`.
    *   Se ejecuta `Reply: Access Denied`.
    *   No se procesa lógica de negocio.

---

## 4. Consideraciones de Producción (DevOps)

### 🌍 Contexto de Ejecución (Webhook URL)
*   **Localhost:** Telegram NO puede ver tu `localhost`. Usas el túnel de n8n (`hooks.n8n.cloud`).
    *   *Riesgo:* La URL del túnel cambia si reinicias n8n (si no eres usuario pago/registrado).
    *   *Solución:* Para producción real, despliega en un VPS con IP estática y Dominio propio.
*   **Production:** `https://api.autoagenda.com/webhook/telegram`. Configurado en el nodo Webhook como "Production URL".

### 🚨 Manejo de Errores y Observabilidad
*   **Fail-Closed:** Si el sub-workflow `02_Security_Firewall` crashea (ej. DB caída), el nodo `Exec: Firewall` lanzará un error.
    *   *Estrategia Actual:* El flujo se detiene. El usuario no recibe respuesta (Telegram reintenta).
    *   *Mejora Futura:* Agregar un nodo **"Error Trigger"** global que capture estos fallos y envíe una alerta al Admin, devolviendo un `200 OK` vacío a Telegram para detener el bucle de reintentos.

### 📈 Escalabilidad
Este Gateway es ligero. La carga pesada está en la Base de Datos.
*   **Cuello de Botella:** La conexión síncrona al Firewall.
*   **Solución v2:** Implementar caché en Redis para el `check_rate_limit` y evitar golpear PostgreSQL en cada mensaje.

---

## 5. Resumen del Capítulo
Has construido una **Aduana Digital Inteligente**.
1.  **Recibe** paquetes JSON crudos.
2.  **Estandariza** la identidad del usuario.
3.  **Audita** la seguridad (vía Firewall).
4.  **Clasifica** la intención.

Este diseño modular permite que mañana agreguemos WhatsApp o Web Chat simplemente añadiendo un nuevo Webhook y normalizando al mismo formato JSON interno. **Eso es Arquitectura.**
