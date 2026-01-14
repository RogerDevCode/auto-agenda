# Solución al Error de Tablas Existentes

**Error:** `relation "idx_event_logs_type_time" already exists`

---

## 🔍 Diagnóstico

Este error indica que ya tienes tablas/índices de AutoAgenda en tu base de datos, probablemente de ejecuciones anteriores.

---

## ✅ Solución 1: Limpiar y Empezar de Nuevo (Recomendado para Dev)

### Paso 1: Ejecutar Script de Limpieza

```bash
# ⚠️ ADVERTENCIA: Esto eliminará TODOS los datos de AutoAgenda
psql "postgresql://..." -f database/cleanup.sql
```

**Qué hace:**

- Elimina todas las tablas de AutoAgenda
- Elimina vistas, funciones, triggers
- Elimina índices huérfanos
- Deja la base de datos limpia

### Paso 2: Ejecutar Migraciones en Orden

```bash
# Ahora ejecutar en orden limpio
psql "postgresql://..." -f database/soft_delete_appointments.sql
psql "postgresql://..." -f database/defensive_constraints.sql
psql "postgresql://..." -f database/status_flow_enhancement.sql
psql "postgresql://..." -f database/seed_master.sql
```

---

## ✅ Solución 2: Modificar Scripts para IF NOT EXISTS

Si quieres mantener datos existentes, modifica los scripts:

### Para schema_migration_v3.sql

Cambiar:

```sql
CREATE INDEX idx_event_logs_type_time ...
```

Por:

```sql
CREATE INDEX IF NOT EXISTS idx_event_logs_type_time ...
```

**Buscar y reemplazar en todos los scripts:**

- `CREATE TABLE` → `CREATE TABLE IF NOT EXISTS`
- `CREATE INDEX` → `CREATE INDEX IF NOT EXISTS`
- `CREATE VIEW` → `CREATE OR REPLACE VIEW`
- `CREATE FUNCTION` → `CREATE OR REPLACE FUNCTION`

---

## ✅ Solución 3: Verificar Estado Actual

Antes de decidir, verifica qué tienes:

```sql
-- Ver tablas existentes
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public'
  AND table_type = 'BASE TABLE'
ORDER BY table_name;

-- Ver índices existentes
SELECT indexname 
FROM pg_indexes 
WHERE schemaname = 'public'
ORDER BY indexname;

-- Ver si tienes datos
SELECT 
    (SELECT COUNT(*) FROM appointments) as appointments,
    (SELECT COUNT(*) FROM users) as users,
    (SELECT COUNT(*) FROM professionals) as professionals;
```

---

## 🚀 Recomendación

**Para Desarrollo/Testing:**

```bash
# Opción más limpia y segura
psql "postgresql://..." -f database/cleanup.sql
# Luego ejecutar migraciones normalmente
```

**Para Producción con Datos:**

- NO usar cleanup.sql
- Modificar scripts para usar `IF NOT EXISTS`
- O saltar scripts ya ejecutados

---

## 📋 Orden Correcto de Ejecución

```bash
# 0. Cleanup (solo si necesitas empezar de cero)
psql < cleanup.sql

# 1. Schema base (solo primera vez)
psql < schema_migration_v3.sql

# 2. Soft delete
psql < soft_delete_appointments.sql

# 3. Defensive constraints
psql < defensive_constraints.sql

# 4. Status flow
psql < status_flow_enhancement.sql

# 5. Seed data
psql < seed_master.sql
```

---

## ⚠️ Prevención Futura

Para evitar este error en el futuro, siempre:

1. **Verificar estado antes de ejecutar:**

   ```sql
   SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';
   ```

2. **Usar transacciones:**

   ```sql
   BEGIN;
   -- tus cambios
   COMMIT; -- o ROLLBACK si hay error
   ```

3. **Mantener log de migraciones ejecutadas:**

   ```sql
   CREATE TABLE IF NOT EXISTS schema_migrations (
       version VARCHAR(50) PRIMARY KEY,
       executed_at TIMESTAMP DEFAULT NOW()
   );
   ```

---

**¿Qué solución prefieres?**

- Opción 1: Limpiar todo y empezar de cero (más simple)
- Opción 2: Mantener datos y modificar scripts
- Opción 3: Verificar primero qué tienes
