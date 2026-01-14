# Arquitectura de Automatización - AutoAgenda (n8n)

## 1. Visión General del Sistema
El backend de "AutoAgenda" no es monolítico. Está compuesto por **Micro-Workflows** desacoplados que se comunican entre sí. Esto permite:
- **Mantenibilidad:** Si falla la lógica de "Disponibilidad", no afecta al "Envío de Mensajes".
- **Reusabilidad:** El módulo de seguridad se usa tanto para el Bot de Telegram como para la Web.

### Diagrama de Flujo de Datos
```mermaid
graph TD
    A[Webhook: Telegram] -->|JSON| B[01_Gateway_Router]
    C[Webhook: Web App] -->|JSON| B
    
    B --> D{02_Security_Firewall}
    D -->|Bloqueado| E[Notificar Rechazo]
    D -->|Aprobado| F[Router de Intención]
    
    F -->|Consultar| G[03_Availability_Engine]
    F -->|Agendar| H[04_Booking_Transaction]
    F -->|Cancelar| I[05_Cancellation_Handler]
    
    G --> J[PostgreSQL] & K[Google Calendar]
    H --> J & K
```

## 2. Variables de Entorno (Credentials)
Para que estos workflows funcionen, n8n necesita las siguientes credenciales configuradas:

| Variable | Descripción | Uso |
| :--- | :--- | :--- |
| `DB_CONNECTION` | Postgres Connection String | Lectura/Escritura de Citas y Usuarios. |
| `TELEGRAM_BOT_TOKEN` | Token del Bot Father | Recibir webhooks y enviar mensajes. |
| `GOOGLE_CALENDAR_OAUTH` | OAuth2 Client | Sincronización bidireccional. |
| `JWT_SECRET` | String Aleatorio | Firmar tokens para la Web App. |
| `SMTP_CONFIG` | User/Pass SMTP | Enviar OTPs (Brevo/SendGrid). |

## 3. Catálogo de Workflows

### 📂 01_Telegram_Gateway (El Portero)
**Responsabilidad:** Recibir TODAS las interacciones entrantes, normalizar los datos y decidir a dónde enviarlos.
- **Trigger:** Webhook (POST).
- **Lógica:** 
  1. Detecta si es Texto (`/start`), Callback (Botón) o WebAppData (Mini App).
  2. Extrae el `telegram_id` o `email`.
  3. Invoca al **Security Firewall**.

### 🛡️ 02_Security_Firewall (La Muralla)
**Responsabilidad:** Proteger el sistema de abuso.
- **Input:** `{ user_id: string, channel: 'telegram'|'web' }`
- **Pasos:**
  1. **Blacklist Check:** `SELECT is_blocked FROM users WHERE ...`
  2. **Rate Limit:** `COUNT(pending_appointments)` > `tenant.max_concurrent`.
  3. **Anti-Spam:** Verifica si el usuario tiene `strikes` > 2.
- **Output:** `{ allowed: boolean, reason: string }`

### ⚙️ 03_Availability_Engine (El Cerebro)
**Responsabilidad:** Calcular qué horas se pueden ofrecer.
- **Lógica Compleja:**
  1. Obtiene "Horario Base" del Profesional (Postgres).
  2. Obtiene "Busy Slots" de Google Calendar (API).
  3. Obtiene "Citas Confirmadas" de Postgres.
  4. **Merge:** Resta (Busy + Confirmadas) del (Horario Base).
  5. Retorna array de slots limpios.

### 💾 04_Booking_Transaction (El Escritor)
**Responsabilidad:** Crear la cita de forma atómica.
- **Pasos:**
  1. **Lock:** Verifica disponibilidad una última vez (race condition check).
  2. **Insert:** Crea row en `appointments` (Status: PENDING).
  3. **Sync:** Crea evento en Google Calendar.
  4. **Notify:** Envía mensaje de éxito al usuario.

## 4. Estructura de Datos Estándar (JSON Contract)
Todos los workflows se pasan este objeto de contexto entre sí:

```json
{
  "ctx": {
    "tenant_id": "uuid-clinic-01",
    "user": {
      "id": "uuid-user-99",
      "telegram_id": 123456789,
      "email": "juan@email.com",
      "name": "Juan Perez"
    },
    "request": {
      "intent": "BOOK_SLOT",
      "payload": {
        "date": "2023-10-27",
        "time": "10:00",
        "professional_id": "uuid-prof-01"
      }
    }
  }
}
```

## 5. Manejo de Errores
- Cada workflow principal tiene un nodo **"Error Trigger"**.
- Si falla, guarda el error en la tabla `audit_logs` de Postgres y notifica al Admin por Telegram si es crítico.
