import os
import sys
import time
import random
import logging
import signal
import configparser
import ssl
from urllib.parse import urlparse, unquote
import pg8000.dbapi
from dotenv import load_dotenv

# --- Configuración Inicial ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, 'config.ini')

# Cargar variables de entorno
load_dotenv(os.path.join(BASE_DIR, '.env'))

# Cargar Configuración (Interpolation desactivada para evitar bugs con %)
config = configparser.ConfigParser(interpolation=None)
if not config.read(CONFIG_PATH):
    print(f"Error Critico: No se encontro {CONFIG_PATH}")
    sys.exit(1)

# Configurar Logging
LOG_FILE = os.path.join(BASE_DIR, config['LOGGING']['file_path'])
logging.basicConfig(
    filename=LOG_FILE,
    level=getattr(logging, config['LOGGING']['level'].upper()),
    format=config['LOGGING']['format'],
    datefmt=config['LOGGING']['date_format']
)

logger = logging.getLogger(__name__)

# --- Variables Globales ---
RUNNING = True
DB_DSN = os.getenv('DB_DSN')

if not DB_DSN:
    # Permitir fallar pero loguear si es importado
    logger.critical("Variable DB_DSN no definida en .env")
    if __name__ == "__main__":
        print("Error: DB_DSN faltante.")
        sys.exit(1)

# --- Manejo de Señales ---
def handle_signal(signum, frame):
    global RUNNING
    logger.info(f"Recibida señal {signum}. Cerrando servicio...")
    RUNNING = False

signal.signal(signal.SIGINT, handle_signal)
signal.signal(signal.SIGTERM, handle_signal)

# --- Logica Principal ---
def get_sleep_time():
    try:
        min_req = int(config['SETTINGS']['min_daily_requests'])
        max_req = int(config['SETTINGS']['max_daily_requests'])
        target_requests_today = random.randint(min_req, max_req)
        avg_interval = 86400 / target_requests_today
        return random.uniform(avg_interval * 0.8, avg_interval * 1.2)
    except Exception as e:
        logger.error(f"Error calculando intervalo: {e}")
        return 3600

def access_db():
    conn = None
    try:
        # Parsear DSN para pg8000 (Driver Puro Python)
        p = urlparse(DB_DSN)
        
        # Contexto SSL para Supabase (Relaxed security for Keep-Alive compatibility)
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        
        conn = pg8000.dbapi.connect(
            user=unquote(p.username or ''),
            password=unquote(p.password or ''),
            host=p.hostname,
            port=p.port or 5432,
            database=p.path.lstrip('/'),
            ssl_context=ssl_ctx
        )
        cur = conn.cursor()
        
        # Ping
        cur.execute("SELECT 1;")
        cur.fetchone()
        
        logger.info("Keep-Alive Ping: Exito.")
        
        cur.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error conectando a DB: {e}")
    finally:
        try:
            if conn:
                conn.close()
        except:
            pass

def main():
    logger.info("--- Servicio Keep-Alive Iniciado (Driver: pg8000) ---")
    while RUNNING:
        try:
            access_db()
            sleep_sec = get_sleep_time()
            logger.debug(f"Durmiendo {sleep_sec:.2f}s...")
            
            waited = 0
            while waited < sleep_sec and RUNNING:
                step = min(5, sleep_sec - waited)
                time.sleep(step)
                waited += step
        except Exception as e:
            logger.critical(f"Error Fatal: {e}")
            sys.exit(1)
    logger.info("--- Servicio Detenido ---")

if __name__ == "__main__":
    main()