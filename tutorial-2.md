# Tutorial 2: El Cortafuegos ("The Iron Gate")

> **Nivel:** Arquitecto de Seguridad (DevSecOps)
> **Objetivo:** Implementar una defensa en profundidad con Rate Limiting, Validación de Identidad y Bloqueo Automático.

Bienvenido a la trinchera. En el Tutorial 1 construimos el Gateway; ahora vamos a instalarle ametralladoras. El workflow `02_Security_Firewall` no es un simple "check"; es un sistema de defensa activo que penaliza el comportamiento malicioso en tiempo real.

## 1. Filosofía de Seguridad: "Fail-Closed" & "Zero Trust"

Nuestra arquitectura se basa en tres pilares innegociables:

1.  **Atomicidad:** El conteo de peticiones y strikes debe ser atómico en la Base de Datos para evitar condiciones de carrera (Race Conditions).
2.  **Validación Temprana:** Si el formato del RUT es inválido, no molestamos al motor de disponibilidad. Rechazo inmediato.
3.  **Fail-Closed:** Si la base de datos no responde, el firewall devuelve `REJECTED`. Nadie pasa por error.

### 🧠 Lógica de Decisión
El Firewall evalúa tres señales de riesgo simultáneamente:
*   **Volumen:** ¿Demasiadas peticiones por minuto? (`Rate Limit`)
*   **Identidad:** ¿El RUT proporcionado es matemáticamente válido? (`Módulo 11`)
*   **Reputación:** ¿El usuario tiene un historial de abuso? (`Strikes` & `Blocklist`)

---

## 2. Anatomía del Flujo: Disección Nodo a Nodo

Este workflow se ejecuta como un **Sub-Workflow** síncrono. Recibe datos, procesa y retorna un veredicto.

### 🟢 Nodo 1: Ingesta (`Execute Workflow Trigger`)
**Rol:** Interfaz de Entrada.
*   **Datos Esperados:** `{ telegram_id: Number, text_content: String }`
*   **Origen:** Proviene directamente del `01_Telegram_Gateway`.

### 🔵 Nodo 2: Auditoría Inmutable (`Log Request`)
**Rol:** Write-Ahead Logging.
*   **Acción:** Inserta el evento en PostgreSQL *antes* de procesarlo.
*   **Query:**
    ```sql
    INSERT INTO request_logs (telegram_id, endpoint, user_agent) 
    VALUES ($1, 'telegram_gateway', 'telegram_bot') 
    RETURNING id;
    ```
*   **Por qué:** Incluso los ataques bloqueados deben quedar registrados para análisis forense.

### 🟡 Nodo 3: Consulta de Estado (`Postgres: Check User & Rate Limit`)
**Rol:** State Retrieval.
*   **Acción:** Ejecuta una función almacenada optimizada (`check_rate_limit`) y hace JOIN con la tabla de usuarios.
*   **Query Compleja:**
    ```sql
    SELECT 
        check_rate_limit($1, 1, 15) as is_rate_limited, 
        COALESCE(u.is_blocked, false) as is_blocked, 
        COALESCE(u.active_strikes, 0) as active_strikes 
    FROM (SELECT $1::BIGINT as tid) AS input 
    LEFT JOIN users u ON u.telegram_id = input.tid;
    ```
*   **Optimización:** Hacemos todo en **una sola consulta** para minimizar la latencia de red (Round-Trip Time).

### ⚙️ Nodo 4: Validación Lógica (`Code: Validate RUT`)
**Rol:** Business Rule Validation.
*   **Lógica (JavaScript):**
    1.  Escanea el `text_content` usando Regex buscando patrones de RUT (ej: `12.345.678-K`).
    2.  Si encuentra uno, aplica el algoritmo **Módulo 11**.
    3.  Retorna `{ isValid: boolean, clean: string }`.
*   **Importante:** Si no hay RUT en el texto, retorna `isValid: true` (no penalizamos mensajes normales como "Hola").

### ⚖️ Nodo 5: El Tribunal (`If: Violation Found?`)
**Rol:** Decision Engine.
*   **Condición (OR):**
    *   `is_blocked == true`
    *   `is_rate_limited == true`
    *   `rut_validation.isValid == false` (Solo si intentó enviar un RUT)
*   **Resultado:** Si *cualquiera* es True, desviamos al flujo de castigo.

### 🔴 Nodo 6: El Castigador (`Postgres: Escalate Strike`)
**Rol:** Active Defense System.
*   **Acción:** Incrementa el contador de strikes y bloquea automáticamente si se cruza el umbral.
*   **Query (UPSERT Atómico):**
    ```sql
    INSERT INTO users (...) VALUES (..., 1, false, ...)
    ON CONFLICT (telegram_id) DO UPDATE SET 
        active_strikes = users.active_strikes + 1,
        is_blocked = CASE WHEN users.active_strikes + 1 >= 3 THEN true ELSE users.is_blocked END;
    ```
*   **Efecto:** Un usuario abusivo se autobloquea sin intervención humana.

---

## 3. Protocolo de Pruebas (Quality Assurance)

Vamos a verificar que el "Iron Gate" sea impenetrable.

### 🧪 Test 1: Validación de RUT (Business Logic)
**Objetivo:** Verificar que el Módulo 11 detecte RUTs falsos.
1.  **Input:** `{ "text_content": "Mi RUT es 12.345.678-1" }` (Digito verificador incorrecto, el real es 5).
2.  **Flujo Esperado:**
    *   `Code: Validate RUT` retorna `isValid: false`.
    *   `If: Violation Found?` deriva a TRUE.
    *   `Postgres: Escalate Strike` suma +1 Strike.
    *   **Salida:** `REJECTED` (Reason: `INVALID_RUT`).

### 🧪 Test 2: Rate Limiting y Auto-Bloqueo (Stress Test)
**Objetivo:** Disparar el sistema de defensa automático.
**Herramienta:** Script de Python (Verificado en desarrollo).

**Escenario:**
1.  Limpiar logs para el usuario `999`.
2.  Inyectar 16 peticiones en < 1 segundo.
3.  **Resultado:**
    *   Petición 1-15: `PASSED` (si el RUT es válido).
    *   Petición 16: `REJECTED` (Reason: `RATE_LIMIT_EXCEEDED`).
    *   Strike Count: Sube a 1.
4.  Repetir la saturación 2 veces más.
5.  **Resultado Final:** Usuario `999` tiene `is_blocked = true`. Cualquier petición futura es rechazada instantáneamente.

---

## 4. Consideraciones de Producción

### 🔍 Observabilidad
*   **Tabla `request_logs`:** Es tu fuente de verdad. Monitorea el volumen de tráfico.
*   **Tabla `users`:** Filtra por `is_blocked = true` para ver a los "caídos en combate".

### ⚡ Performance Tuning
*   **Índices:** La columna `telegram_id` en `request_logs` tiene un índice B-Tree. Sin esto, el `check_rate_limit` se volvería lento conforme la tabla crece a millones de filas.
*   **Limpieza:** Configura un cron job (pg_cron o n8n) para borrar logs antiguos (> 7 días) y mantener la tabla ligera. `DELETE FROM request_logs WHERE created_at < NOW() - INTERVAL '7 days';`.

---

## 5. Resumen del Capítulo
Has implementado un sistema de seguridad que duerme con un ojo abierto.
1.  **Detecta** anomalías de tráfico y datos.
2.  **Valida** reglas de negocio complejas (RUT).
3.  **Reacciona** escalando penalizaciones automáticamente.

Ahora que la fortaleza es segura, podemos permitir que los usuarios "buenos" accedan al tesoro: **El Motor de Disponibilidad**.