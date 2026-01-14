# Tutorial 3: El Motor de Disponibilidad ("The Brain")

> **Nivel:** Arquitecto de Backend (Algoritmia)
> **Objetivo:** Calcular slots libres cruzando múltiples fuentes de verdad con aritmética de fechas precisa.

Has construido el Router y el Firewall. Ahora entramos en el núcleo del negocio. El `03_Availability_Engine` es un sistema determinista que debe responder una pregunta simple pero engañosa: *"¿Tiene hora el Doctor el martes?"*

## 1. El Desafío del Tiempo (Timezones & State)
Antes de tocar un nodo, entiende esto:
*   **Postgres (Appointments):** Guarda en `TIMESTAMP WITH TIME ZONE` (UTC por convención).
*   **Postgres (Schedules):** Guarda reglas abstractas (`Lunes 09:00`). ¿09:00 UTC o Santiago? **Respuesta:** Hora Local del Tenant.
*   **Google Calendar:** Guarda eventos en tiempo real con offsets dinámicos.

**La Regla de Oro:**
> "Generamos slots en Hora Local, normalizamos a UTC para comparar, y mostramos en Hora Local al usuario."

## 2. Anatomía del Flujo: Paralelismo y Fusión

Este workflow usa un patrón **Scatter-Gather** (Dispersar y Recolectar) para maximizar la performance.

### ⚡ Fase 1: Fetch Paralelo
Disparamos tres peticiones simultáneas desde el nodo `Set: Input Context`:

1.  **Track A (Reglas):** `Postgres: Get Schedule Rules`.
    *   Obtiene la configuración base del profesional (ej: Lunes 9-18h, Slots de 30m).
    *   *Optimización:* Join con `tenants` para saber su Timezone.
2.  **Track B (Bloqueos Internos):** `Postgres: Get Internal Busy`.
    *   Busca citas `pending` o `confirmed` en nuestra DB.
    *   Filtra por rango de fechas para no traer basura histórica.
3.  **Track C (Bloqueos Externos):** `Google Calendar: Get Events`.
    *   Trae "Busy" time desde la agenda personal del doctor.
    *   *Resiliencia:* Configurado con `Continue On Fail`. Si Google se cae, el sistema sigue funcionando (aunque con riesgo de double-booking, degradación aceptable en emergencias).

### 🧩 Fase 2: El Merge
El nodo `Merge: Data Sources` (Modo: Combine > Merge By Position) espera a que los tres hilos terminen. Es una barrera de sincronización.

### 🧠 Fase 3: El Algoritmo (Code Node)
Aquí ocurre la magia. Usamos JavaScript (`moment-timezone`) porque SQL no es bueno para iteraciones de calendario.

**Algoritmo de Sustracción de Intervalos:**

```javascript
// Pseudocódigo de la Lógica Implementada

List<Slot> availableSlots = [];
List<Interval> busy = [...appointments, ...gcalEvents];

For (Day d : DateRange) {
   Rule rule = FindSchedule(d.weekday);
   
   // Generar Slots Teóricos
   Clock cursor = rule.start_time;
   While (cursor + duration <= rule.end_time) {
       Slot candidate = { start: cursor, end: cursor + duration };
       
       // Detectar Colisión
       Boolean collision = busy.exists(b => 
           (b.start < candidate.end) && (b.end > candidate.start)
       );
       
       if (!collision) availableSlots.push(candidate);
       
       cursor += duration;
   }
}
```

---

## 3. Protocolo de Pruebas (Quality Assurance)

La disponibilidad es crítica. Un falso positivo (mostrar hora ocupada) es fatal. Un falso negativo (ocultar hora libre) es pérdida de dinero.

### 🧪 Test 1: La Cita Fantasma (Internal Collision)
1.  **Setup:** Inserta una cita manual en Postgres para mañana a las 10:00 AM.
2.  **Acción:** Ejecuta el workflow manualmente con fecha de mañana.
3.  **Resultado:** El slot de las 10:00 AM **NO** debe aparecer en el JSON de salida. Los slots de 09:30 y 10:30 sí.

### 🧪 Test 2: El Bloqueo de Google (External Collision)
1.  **Setup:** Crea un evento en tu Google Calendar asociado: "Dentista" mañana a las 11:00 AM.
2.  **Acción:** Ejecuta el workflow.
3.  **Resultado:** El slot de las 11:00 AM desaparece.
    *   *Nota:* Si el evento de Google dura 45 min (11:00 - 11:45) y tus slots son de 30 min, debe bloquear tanto el slot de las 11:00 como el de las 11:30 (porque 11:30 choca con los 15 min restantes del dentista).

### 🧪 Test 3: Timezone Drift
1.  **Setup:** Cambia la config del Tenant a `America/New_York` (-1h vs Santiago en invierno).
2.  **Acción:** Ejecuta.
3.  **Resultado:** Los slots deben desplazarse según la hora local solicitada.

---

## 4. Consideraciones de Producción

### 🚀 Escalabilidad (Caching)
Calcular disponibilidad es costoso (CPU intenso en el Loop).
*   **Problema:** Si 100 usuarios piden hora al mismo tiempo, el Code Node puede saturar la CPU de n8n.
*   **Solución (Futura):** Implementar Caché (Redis).
    *   Key: `avail:prof_uuid:week_42`
    *   TTL: 5 minutos.
    *   Solo invalidar caché cuando entra una nueva reserva.

### 🛡️ Integridad de Datos
*   **Concurrency:** Entre que el usuario *ve* la hora y la *reserva*, otro pudo haberla tomado.
*   **Solución:** Este workflow solo *muestra*. El workflow de Reserva (`04_Booking_Transaction`) debe hacer una **Verificación Final Atómica** antes de insertar.

---

## 5. Resumen del Capítulo
Has creado un "Cerebro Temporal".
1.  **Abstrae** la complejidad de múltiples calendarios.
2.  **Unifica** el tiempo en una sola línea temporal coherente.
3.  **Protege** al profesional de conflictos de agenda.

Ahora que sabemos *cuándo* se puede, vamos a construir el mecanismo para *hacerlo*: **La Transacción de Reserva**.
