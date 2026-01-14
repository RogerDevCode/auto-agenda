import os
import pg8000.native
from dotenv import load_dotenv
import re
import ssl

# Cargar entorno
dotenv_path = os.path.join('db_keepalive', '.env')
load_dotenv(dotenv_path)

# Configurar conexión (SSL Permisivo para pruebas)
dsn = os.getenv('DB_DSN')
match = re.match(r'postgresql://(?P<user>[^:]+):(?P<password>[^@]+)@(?P<host>[^:]+):(?P<port>\d+)/(?P<dbname>.+)', dsn)
config = match.groupdict()
if '?' in config['dbname']: config['dbname'] = config['dbname'].split('?')[0]

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

try:
    db = pg8000.native.Connection(
        user=config['user'], 
        password=config['password'], 
        host=config['host'], 
        port=int(config['port']),
        database=config['dbname'], 
        ssl_context=ssl_context
    )
    
    # Consultar últimos logs
    print("--- 🔍 Últimos 3 Eventos en Request Logs ---")
    results = db.run("SELECT id, telegram_id, created_at, endpoint FROM request_logs ORDER BY created_at DESC LIMIT 3")
    
    if not results:
        print("❌ No se encontraron logs. El Webhook no conectó con la DB.")
    else:
        for row in results:
            print(f"✅ Log ID: {row[0]} | TG ID: {row[1]} | Time: {row[2]}")

    # Verificar Estado del Usuario
    print("\n--- 👤 Estado del Usuario 999999999 ---")
    user = db.run("SELECT active_strikes, is_blocked FROM users WHERE telegram_id = 999999999")
    if user:
        print(f"Strikes: {user[0][0]} | Bloqueado: {user[0][1]}")
    else:
        print("⚠️ El usuario no existe en la tabla (Normal si es la primera vez y el Firewall solo lee)")

except Exception as e:
    print(f"Error: {e}")
