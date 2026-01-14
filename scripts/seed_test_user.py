import os
import pg8000.native
from dotenv import load_dotenv
import re
import ssl

dotenv_path = os.path.join('db_keepalive', '.env')
load_dotenv(dotenv_path)

# Parse DSN
dsn = os.getenv('DB_DSN')
match = re.match(r'postgresql://(?P<user>[^:]+):(?P<password>[^@]+)@(?P<host>[^:]+):(?P<port>\d+)/(?P<dbname>.+)', dsn)
config = match.groupdict()
if '?' in config['dbname']: config['dbname'] = config['dbname'].split('?')[0]

# SSL Bypass
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

TEST_TELEGRAM_ID = 999999999

try:
    db = pg8000.native.Connection(
        user=config['user'], 
        password=config['password'], 
        host=config['host'], 
        port=int(config['port']), 
        database=config['dbname'], 
        ssl_context=ssl_context
    )
    
    print("--- 🛠️ Seeding Test Environment (v3.0 compatible) ---")

    # 1. Ensure Default Tenant exists
    db.run("""
        INSERT INTO tenants (name, slug, config)
        VALUES ('Default Test Tenant', 'test-tenant', '{\"timezone\": \"America/Santiago\", \"min_notice_hours\": 2}')
        ON CONFLICT (slug) DO NOTHING;
    """)
    tenant_id = db.run("SELECT id FROM tenants WHERE slug = 'test-tenant'")[0][0]
    print(f"✅ Tenant 'test-tenant' ready (ID: {tenant_id}).")

    # 2. Ensure User exists
    db.run("""
        INSERT INTO users (telegram_id, first_name, last_name, email, active_strikes, is_blocked)
        VALUES (:tid, 'Test', 'User', 'test@autoagenda.com', 0, false)
        ON CONFLICT (telegram_id) DO UPDATE 
        SET active_strikes = 0, is_blocked = false;
    """, tid=TEST_TELEGRAM_ID)
    print(f"✅ User {TEST_TELEGRAM_ID} secured in DB.")

    # 3. Ensure Professional exists and is linked via telegram_id
    db.run("""
        INSERT INTO professionals (tenant_id, name, email, telegram_id, public_booking_enabled)
        VALUES (:tenant_id, 'Dr. Test Assistant', 'pro@test.com', :tid, true)
        ON CONFLICT (telegram_id) DO UPDATE 
        SET tenant_id = :tenant_id, public_booking_enabled = true;
    """, tenant_id=tenant_id, tid=TEST_TELEGRAM_ID)
    print(f"✅ Professional record linked to Telegram ID {TEST_TELEGRAM_ID}.")

    # 4. Verify status
    user_status = db.run("SELECT telegram_id, active_strikes, is_blocked FROM users WHERE telegram_id = :tid", tid=TEST_TELEGRAM_ID)
    pro_status = db.run("SELECT id, name, telegram_id FROM professionals WHERE telegram_id = :tid", tid=TEST_TELEGRAM_ID)
    
    print(f"\n[Verification]")
    print(f"User Status: {user_status[0]}")
    print(f"Pro Status:  {pro_status[0]}")

except Exception as e:
    print(f"❌ Error seeding data: {e}")