#!/bin/bash
set -e  # Exit on error

# ============================================================================
# AutoAgenda - Script de Reinstalación Completa
# ============================================================================
# Este script hace DROP de todo y reinstala desde cero
# ============================================================================

# CONFIGURACIÓN - EDITAR AQUÍ
DB_URL="postgresql://postgres.zfcnhhvnpxhuxmmfsdvm:J2elmEn7C7W1vsJg@aws-1-us-east-1.pooler.supabase.com:6543/postgres?sslmode=require"

# Colores para output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 AutoAgenda - Reinstalación Completa${NC}"
echo "======================================"
echo ""

# Verificar conexión
echo -e "${YELLOW}Verificando conexión a base de datos...${NC}"
if ! psql "$DB_URL" -c "SELECT 1;" > /dev/null 2>&1; then
    echo "❌ Error: No se puede conectar a la base de datos"
    echo "Verifica DB_URL en el script"
    exit 1
fi
echo -e "${GREEN}✅ Conexión exitosa${NC}"
echo ""

# Cleanup
echo -e "${BLUE}🧹 [1/9] Limpiando base de datos...${NC}"
psql "$DB_URL" -f 00_cleanup.sql
echo -e "${GREEN}✅ Cleanup completado${NC}"
echo ""

# Schema
echo -e "${BLUE}📦 [2/9] Creando schema base...${NC}"
psql "$DB_URL" -f 01_init_schema_master.sql
echo -e "${GREEN}✅ Schema creado${NC}"
echo ""

# Soft Delete
echo -e "${BLUE}🗑️ [3/9] Implementando soft delete...${NC}"
psql "$DB_URL" -f 02_soft_delete_appointments.sql
echo -e "${GREEN}✅ Soft delete implementado${NC}"
echo ""

# Defensive Constraints
echo -e "${BLUE}🛡️ [4/9] Agregando constraints defensivos...${NC}"
psql "$DB_URL" -f 03_defensive_constraints.sql
echo -e "${GREEN}✅ Constraints agregados${NC}"
echo ""

# Status Flow
echo -e "${BLUE}📊 [5/9] Implementando flujo de estados...${NC}"
psql "$DB_URL" -f 04_status_flow_enhancement.sql
echo -e "${GREEN}✅ Flujo de estados implementado${NC}"
echo ""

# Seed
echo -e "${BLUE}🌱 [6/9] Sembrando datos de prueba...${NC}"
psql "$DB_URL" -f 08_seed_master.sql
echo -e "${GREEN}✅ Datos sembrados${NC}"
echo ""

# Soft Delete Universal
echo -e "${BLUE}🗑️ [7/9] Aplicando Soft Delete Universal...${NC}"
psql "$DB_URL" -f 09_universal_soft_delete.sql
echo -e "${GREEN}✅ Soft Delete Universal aplicado${NC}"
echo ""

# Audit System
echo -e "${BLUE}📜 [8/9] Activando Sistema de Auditoría...${NC}"
psql "$DB_URL" -f 10_audit_system.sql
echo -e "${GREEN}✅ Sistema de Auditoría activo${NC}"
echo ""

# RLS Hardening
echo -e "${BLUE}🛡️ [9/9] Aplicando RLS Hardening...${NC}"
psql "$DB_URL" -f 11_rls_hardening.sql
echo -e "${GREEN}✅ RLS Hardening aplicado${NC}"
echo ""

echo "======================================"
echo -e "${GREEN}🎉 INSTALACIÓN COMPLETADA${NC}"
echo "======================================"
echo ""

# Verificación
echo -e "${BLUE}📊 Verificación Final:${NC}"
psql "$DB_URL" -c "SELECT 
    (SELECT COUNT(*) FROM tenants) as tenants,
    (SELECT COUNT(*) FROM professionals) as professionals,
    (SELECT COUNT(*) FROM users) as users,
    (SELECT COUNT(*) FROM schedules) as schedules,
    (SELECT COUNT(*) FROM services) as services,
    (SELECT COUNT(*) FROM appointments) as appointments,
    (SELECT COUNT(*) FROM audit_logs) as audit_logs;"

echo -e "${BLUE}🔒 Estado RLS:${NC}"
psql "$DB_URL" -c "SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public' AND rowsecurity = true;"

echo ""
echo -e "${GREEN}✅ Base de datos lista para usar${NC}"
echo -e "${YELLOW}🎯 Siguiente paso: Cargar workflows a n8n${NC}"
echo ""