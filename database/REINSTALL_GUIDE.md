# Guía Rápida: Limpiar y Reinstalar Base de Datos

**Situación:** Error de tablas existentes  
**Solución:** DROP completo y reinstalación limpia

---

## 🚀 Pasos Exactos a Seguir

### 1. Ejecutar Cleanup (DROP de todo)

```bash
psql "postgresql://postgres:[PASSWORD]@[HOST]:5432/postgres" -f database/cleanup.sql
```

**Resultado esperado:**

```
CLEANUP COMPLETADO
Base de datos limpia y lista para migraciones
```

---

### 2. Ejecutar Migraciones en Orden

```bash
# Conectar a la base de datos
psql "postgresql://postgres:[PASSWORD]@[HOST]:5432/postgres"

# Dentro de psql:
\i /home/manager/Sync/N8N\ Projects/AutoAgenda/database/schema_migration_v3.sql
\i /home/manager/Sync/N8N\ Projects/AutoAgenda/database/soft_delete_appointments.sql
\i /home/manager/Sync/N8N\ Projects/AutoAgenda/database/defensive_constraints.sql
\i /home/manager/Sync/N8N\ Projects/AutoAgenda/database/status_flow_enhancement.sql
\i /home/manager/Sync/N8N\ Projects/AutoAgenda/database/seed_master.sql
```

**O desde bash:**

```bash
DB_URL="postgresql://postgres:[PASSWORD]@[HOST]:5432/postgres"

echo "🧹 Limpiando base de datos..."
psql "$DB_URL" -f database/cleanup.sql

echo "📦 Creando schema..."
psql "$DB_URL" -f database/schema_migration_v3.sql

echo "🗑️ Soft delete..."
psql "$DB_URL" -f database/soft_delete_appointments.sql

echo "🛡️ Defensive constraints..."
psql "$DB_URL" -f database/defensive_constraints.sql

echo "📊 Status flow..."
psql "$DB_URL" -f database/status_flow_enhancement.sql

echo "🌱 Seeding data..."
psql "$DB_URL" -f database/seed_master.sql

echo "✅ COMPLETADO!"
```

---

### 3. Verificar Instalación

```sql
-- Contar tablas (esperado: ~10)
SELECT COUNT(*) FROM information_schema.tables 
WHERE table_schema = 'public' AND table_type = 'BASE TABLE';

-- Ver datos sembrados
SELECT 
    (SELECT COUNT(*) FROM tenants) as tenants,
    (SELECT COUNT(*) FROM professionals) as professionals,
    (SELECT COUNT(*) FROM users) as users,
    (SELECT COUNT(*) FROM appointments) as appointments;

-- Esperado:
-- tenants: 2
-- professionals: 3
-- users: 4
-- appointments: 3
```

---

## ⚡ Script Todo-en-Uno

Crea este archivo: `database/reinstall.sh`

```bash
#!/bin/bash
set -e  # Exit on error

DB_URL="postgresql://postgres:[TU_PASSWORD]@[TU_HOST]:5432/postgres"

echo "🚀 AutoAgenda - Reinstalación Completa"
echo "======================================"
echo ""

# Cleanup
echo "🧹 [1/6] Limpiando base de datos..."
psql "$DB_URL" -f cleanup.sql
echo "✅ Cleanup completado"
echo ""

# Schema
echo "📦 [2/6] Creando schema base..."
psql "$DB_URL" -f schema_migration_v3.sql
echo "✅ Schema creado"
echo ""

# Soft Delete
echo "🗑️ [3/6] Implementando soft delete..."
psql "$DB_URL" -f soft_delete_appointments.sql
echo "✅ Soft delete implementado"
echo ""

# Defensive Constraints
echo "🛡️ [4/6] Agregando constraints defensivos..."
psql "$DB_URL" -f defensive_constraints.sql
echo "✅ Constraints agregados"
echo ""

# Status Flow
echo "📊 [5/6] Implementando flujo de estados..."
psql "$DB_URL" -f status_flow_enhancement.sql
echo "✅ Flujo de estados implementado"
echo ""

# Seed
echo "🌱 [6/6] Sembrando datos de prueba..."
psql "$DB_URL" -f seed_master.sql
echo "✅ Datos sembrados"
echo ""

echo "======================================"
echo "🎉 INSTALACIÓN COMPLETADA"
echo "======================================"
echo ""

# Verificación
echo "📊 Verificación:"
psql "$DB_URL" -c "SELECT 
    (SELECT COUNT(*) FROM tenants) as tenants,
    (SELECT COUNT(*) FROM professionals) as professionals,
    (SELECT COUNT(*) FROM users) as users,
    (SELECT COUNT(*) FROM appointments) as appointments;"

echo ""
echo "✅ Base de datos lista para usar"
echo "🎯 Siguiente paso: Cargar workflows a n8n"
```

**Ejecutar:**

```bash
cd /home/manager/Sync/N8N\ Projects/AutoAgenda/database
chmod +x reinstall.sh
./reinstall.sh
```

---

## 🎯 Resumen

1. **Cleanup:** `cleanup.sql` - Elimina todo
2. **Schema:** `schema_migration_v3.sql` - Crea tablas base
3. **Soft Delete:** `soft_delete_appointments.sql` - Agrega soft delete
4. **Constraints:** `defensive_constraints.sql` - Agrega validaciones
5. **Status Flow:** `status_flow_enhancement.sql` - Agrega estados
6. **Seed:** `seed_master.sql` - Datos de prueba

**Tiempo total:** ~2-3 minutos

---

**Siguiente:** Cargar workflows a n8n (ver `CARGAR_WORKFLOWS.md`)
