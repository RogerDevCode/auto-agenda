import os
import sys
import logging

# Configurar logger a consola para ver el resultado inmediatamente
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

print("--- Iniciando Prueba de Conexión Real ---")

try:
    import main
except Exception as e:
    print(f"Error importando main: {e}")
    sys.exit(1)

print(f"DSN detectado: {main.DB_DSN}")

if not main.DB_DSN:
    print("ERROR: No se leyó DB_DSN del .env")
    sys.exit(1)

print("Intentando conectar a Supabase...")
# Llamamos a la función real
main.access_db()

print("--- Prueba Finalizada. Revisa el mensaje arriba (INFO: Exito / ERROR: Fallo) ---")
