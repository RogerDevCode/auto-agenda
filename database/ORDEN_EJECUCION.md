# Orden de Ejecución de Scripts SQL

**Fecha:** 2026-01-13  
**Objetivo:** Ejecutar migraciones SQL en orden correcto (Archivos Renombrados)

---

## 📋 Scripts Renombrados y Ordenados

Los archivos han sido renombrados para facilitar su ejecución secuencial:

1. `00_cleanup.sql` - Limpieza total (SOLO DESARROLLO)
2. `01_init_schema_master.sql` - Schema Base (CREATE TABLES)
3. `02_soft_delete_appointments.sql` - Implementación Soft Delete
4. `03_defensive_constraints.sql` - Constraints Defensivos + DLQ
5. `04_status_flow_enhancement.sql` - Máquina de Estados de Citas
6. `05_verify_indexes.sql` - Verificación de Índices
7. `06_timezone_validation.sql` - Validación de Timezones
8. `07_professional_selection.sql` - (Futuro) Selección Múltiple
9. `08_seed_master.sql` - Datos de Prueba (Seed)

---

## ✅ Guía de Ejecución

### Para Instalación Limpia (Desarrollo)

Ejecutar script automático (actualizado):
```bash
cd database
./reinstall.sh
```

O manualmente:

```bash
# 1. Limpieza
psql < 00_cleanup.sql

# 2. Schema
psql < 01_schema_migration_v3.sql

# 3. Features
psql < 02_soft_delete_appointments.sql
psql < 03_defensive_constraints.sql
psql < 04_status_flow_enhancement.sql

# 4. Datos
psql < 08_seed_master.sql
```

### Para Producción (Incremental)

Si ya tienes el schema base, ejecuta solo los faltantes en orden:

```bash
# Ejemplo: Si ya tienes schema v3, sigue con el 02
psql < 02_soft_delete_appointments.sql
psql < 03_defensive_constraints.sql
psql < 04_status_flow_enhancement.sql
```

---

## ⚠️ Notas Importantes

- `99_init_schema_reconstructed.sql` es un backup consolidado del schema completo. No es necesario ejecutarlo si sigues el orden del 01 al 04.
- Siempre verifica la conexión a la base de datos correcta antes de ejecutar `00_cleanup.sql`.