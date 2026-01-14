import os
import pg8000.native
from dotenv import load_dotenv
import re
import ssl

# Cargar entorno
dotenv_path = os.path.join('db_keepalive', '.env')
load_dotenv(dotenv_path)

# Configurar conexión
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
    
    tables = ['users', 'professionals', 'services', 'appointments', 'schedules', 'tenants']
    
    for table in tables:
        print(f"\n--- Table: {table} ---")
        try:
            query = f"SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name = '{table}'"
            cols = db.run(query)
            if not cols:
                print(f"Table '{table}' not found.")
            else:
                for col in cols:
                    print(f"{col[0]} ({col[1]}) - Nullable: {col[2]}")
        except Exception as e:
            print(f"Error inspecting {table}: {e}")

except Exception as e:
    print(f"Connection Error: {e}")
