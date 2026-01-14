# Security Architecture & Hardening Guide

Este documento describe la estrategia de seguridad implementada para **AutoAgenda SaaS**, priorizando la protección de datos sensibles (Salud/Personal) sin comprometer la usabilidad.

## 1. Estrategia de Defensa en Profundidad

### A. Capa de Infraestructura (WAF & DDoS)
*Recomendación (Fuera de n8n):*
*   **Cloudflare:** Configurar delante del dominio del Webhook de n8n.
    *   **Reglas:** Bloquear países fuera de LATAM (si el mercado es solo Chile).
    *   **Rate Limiting:** Limitar `/webhook/telegram` a ~100 req/min por IP.
    *   **Bot Fight Mode:** Activado.

### B. Capa de Aplicación (n8n Firewall)
Implementada en `02_Security_Firewall` y Base de Datos.

1.  **Rate Limiting (Aplicativo):**
    *   Usamos PostgreSQL (`request_logs`) para contar peticiones por usuario.
    *   **Límite:** 20 interacciones por minuto (evita spam de botones).
    *   **Acción:** Bloqueo temporal silencioso.

2.  **Validación de Identidad (RUT & OTP):**
    *   **RUT:** Algoritmo Módulo 11 (ya implementado).
    *   **2FA (Web):** Para usuarios web, es obligatorio validar Email (OTP de 6 dígitos con expiración de 5 min).
    *   **Telegram:** Se confía en la autenticación de la plataforma (Telegram verifica celular), pero se monitorea el `telegram_id` contra listas negras.

3.  **RBAC (Role-Based Access Control):**
    *   **Owner:** Gestión total del Tenant (Pagos, Config).
    *   **Admin:** Gestión de Profesionales y Horarios.
    *   **Staff:** Solo ver/gestionar sus propias citas.
    *   *Implementación:* Columna `role` en tabla `professionals`.

### C. Capa de Datos (Encryption & Audit)

1.  **Cifrado en Reposo (Encryption at Rest):**
    *   **Pgcrypto:** Utilizamos `pgp_sym_encrypt` para campos sensibles.
    *   **Campos Cifrados:** `appointments.user_notes` (Historial clínico breve).
    *   **Key Management:** La clave de cifrado (`ENCRYPTION_KEY`) se guarda como Variable de Entorno en n8n, **nunca** en el código o repositorio.

2.  **Auditoría Inmutable:**
    *   Tabla `audit_logs` registra eventos críticos (`CANCELLATION`, `LOGIN_FAIL`, `VIEW_MEDICAL_DATA`).
    *   Incluye IP, Actor y Timestamp.

---

## 2. Implementación Técnica (Cómo usar)

### Cifrado de Notas (Ejemplo SQL en n8n)
Cuando guardes una nota médica:

```sql
INSERT INTO appointments (..., encrypted_notes)
VALUES (
  ...,
  pgp_sym_encrypt($json.nota_medica, '{{ $env.ENCRYPTION_KEY }}')
);
```

Cuando leas una nota (solo para el profesional autorizado):

```sql
SELECT pgp_sym_decrypt(encrypted_notes, '{{ $env.ENCRYPTION_KEY }}') as nota
FROM appointments WHERE ...
```

### Rate Limiting (Check Automático)
El nodo de Postgres ejecutará la función:
```sql
SELECT check_rate_limit($json.telegram_id, 1, 20) as is_rate_limited;
```
Si devuelve `true`, el workflow se detiene inmediatamente.
