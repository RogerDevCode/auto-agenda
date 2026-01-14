import os
import pg8000.native
from dotenv import load_dotenv
import re
import ssl
import uuid
from datetime import datetime, timedelta
import random

# Load Environment
dotenv_path = os.path.join('db_keepalive', '.env')
load_dotenv(dotenv_path)

# Connect
dsn = os.getenv('DB_DSN')
if not dsn:
    raise ValueError("DB_DSN not found in environment")

match = re.match(r'postgresql://(?P<user>[^:]+):(?P<password>[^@]+)@(?P<host>[^:]+):(?P<port>\d+)/(?P<dbname>.+)', dsn)
config = match.groupdict()
if '?' in config['dbname']: config['dbname'] = config['dbname'].split('?')[0]

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

conn = pg8000.native.Connection(
    user=config['user'], 
    password=config['password'], 
    host=config['host'], 
    port=int(config['port']),
    database=config['dbname'], 
    ssl_context=ssl_context
)

def run_sql(query, params=None):
    try:
        if params:
            return conn.run(query, **params)
        return conn.run(query)
    except Exception as e:
        print(f"SQL Error: {e} \nQuery: {query}")
        return []

print("🚀 Starting Database Seeding for AutoAgenda...")

# 1. SCHEMA UPDATES
print("\n--- 🛠 Phase 1: Schema Updates ---")

# Create Services Table
run_sql("""
CREATE TABLE IF NOT EXISTS services (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID REFERENCES tenants(id),
    name VARCHAR(100) NOT NULL,
    duration_minutes INTEGER NOT NULL,
    price DECIMAL(10,2) DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
""")
print("✅ Table 'services' ensured.")

# Add service_id to appointments
try:
    run_sql("ALTER TABLE appointments ADD COLUMN IF NOT EXISTS service_id UUID REFERENCES services(id);")
    print("✅ Column 'service_id' added to 'appointments'.")
except Exception as e:
    print(f"⚠️ Could not add service_id (might exist): {e}")

# 2. SEED TENANT
print("\n--- 🏢 Phase 2: Tenant & Professional ---")
tenant_slug = "autoagenda-demo"
tenant = run_sql("SELECT id FROM tenants WHERE slug = :slug", {"slug": tenant_slug})

if not tenant:
    tenant_id = run_sql("""
        INSERT INTO tenants (name, slug, contact_email, config, security_config, is_active)
        VALUES ('AutoAgenda Demo', :slug, 'admin@autoagenda.com', '{\"timezone\": \"America/Santiago\", \"min_notice_hours\": 2}', '{}', true)
        RETURNING id
    """, {"slug": tenant_slug})[0][0]
    print(f"✅ Created Tenant: {tenant_id}")
else:
    tenant_id = tenant[0][0]
    print(f"ℹ️  Using Tenant: {tenant_id}")

# 3. SEED PROFESSIONAL (Roger Gallegos)
telegram_id = 999999999
prof = run_sql("SELECT id FROM professionals WHERE telegram_id = :tid", {"tid": telegram_id})

if not prof:
    # Check if exists by name to avoid duplicate with different tid (if any)
    prof_by_name = run_sql("SELECT id FROM professionals WHERE name = 'Roger Gallegos'")
    if prof_by_name:
         prof_id = prof_by_name[0][0]
         run_sql("UPDATE professionals SET telegram_id = :tid WHERE id = :pid", {"tid": telegram_id, "pid": prof_id})
         print(f"✅ Updated Roger Gallegos with Telegram ID: {telegram_id}")
    else:
        prof_id = run_sql("""
            INSERT INTO professionals (tenant_id, name, email, telegram_id, public_booking_enabled, is_active)
            VALUES (:tid, 'Roger Gallegos', 'roger@example.com', :tgid, true, true)
            RETURNING id
        """, {"tid": tenant_id, "tgid": telegram_id})[0][0]
        print(f"✅ Created Professional: Roger Gallegos ({prof_id})")
else:
    prof_id = prof[0][0]
    print(f"ℹ️  Found Professional: Roger Gallegos ({prof_id})")

# 4. SEED SERVICES
print("\n--- 📋 Phase 3: Services ---")
services_data = [
    {"name": "Consultoría Rápida", "duration": 30, "price": 15000},
    {"name": "Sesión Estándar", "duration": 60, "price": 30000},
    {"name": "Deep Dive Técnico", "duration": 90, "price": 50000}
]

service_ids = []
for s in services_data:
    svc = run_sql("SELECT id FROM services WHERE name = :name AND tenant_id = :tid", {"name": s['name'], "tid": tenant_id})
    if not svc:
        sid = run_sql("""
            INSERT INTO services (tenant_id, name, duration_minutes, price)
            VALUES (:tid, :name, :dur, :price)
            RETURNING id
        """, {"tid": tenant_id, "name": s['name'], "dur": s['duration'], "price": s['price']})[0][0]
        print(f"✅ Created Service: {s['name']}")
    else:
        sid = svc[0][0]
        print(f"ℹ️  Service Exists: {s['name']}")
    service_ids.append(sid)

# 5. SEED SCHEDULE (Mon-Fri, 09:00-13:00, 14:00-18:00)
print("\n--- 📅 Phase 4: Schedule ---")
run_sql("DELETE FROM schedules WHERE professional_id = :pid", {"pid": prof_id})
print("ℹ️  Cleared old schedules")

days = [1, 2, 3, 4, 5] # Mon-Fri
for day in days:
    # Morning Block
    run_sql("""
        INSERT INTO schedules (professional_id, day_of_week, start_time, end_time, slot_duration_minutes)
        VALUES (:pid, :day, '09:00:00', '13:00:00', 30)
    """, {"pid": prof_id, "day": day})
    # Afternoon Block
    run_sql("""
        INSERT INTO schedules (professional_id, day_of_week, start_time, end_time, slot_duration_minutes)
        VALUES (:pid, :day, '14:00:00', '18:00:00', 30)
    """, {"pid": prof_id, "day": day})
print("✅ Set Schedule: Mon-Fri (09-13, 14-18)")

# 6. SEED USERS (Customers)
print("\n--- 👥 Phase 5: Customers ---")
customers = [
    {"name": "Alice Probadora", "rut": "12345678-9", "tg": 1001},
    {"name": "Bob Tester", "rut": "98765432-1", "tg": 1002},
    {"name": "Charlie QA", "rut": "11223344-5", "tg": 1003}
]

customer_ids = []
for c in customers:
    u = run_sql("SELECT id FROM users WHERE telegram_id = :tg", {"tg": c['tg']})
    if not u:
        uid = run_sql("""
            INSERT INTO users (first_name, rut, telegram_id, reputation_score)
            VALUES (:name, :rut, :tg, 100)
            RETURNING id
        """, {"name": c['name'], "rut": c['rut'], "tg": c['tg']})[0][0]
        print(f"✅ Created User: {c['name']}")
    else:
        uid = u[0][0]
    customer_ids.append(uid)

# 7. SEED APPOINTMENTS (Jan & Feb 2026)
print("\n--- 🗓️ Phase 6: Appointments ---")

# Helpers
def random_date(start, end):
    delta = end - start
    int_delta = (delta.days * 24 * 60 * 60) + delta.seconds
    random_second = random.randrange(int_delta)
    return start + timedelta(seconds=random_second)

jan_start = datetime(2026, 1, 1, 9, 0, 0)
jan_end = datetime(2026, 1, 31, 18, 0, 0)
feb_start = datetime(2026, 2, 1, 9, 0, 0)
feb_end = datetime(2026, 2, 28, 18, 0, 0)

def create_appointment(start_dt, duration, user_id, service_id, status='confirmed'):
    end_dt = start_dt + timedelta(minutes=duration)
    try:
        run_sql("""
            INSERT INTO appointments (
                tenant_id, professional_id, user_id, service_id, 
                start_time, end_time, status, created_at
            ) VALUES (
                :tid, :pid, :uid, :sid,
                :start, :end, :status, NOW()
            )
        """, {
            "tid": tenant_id, "pid": prof_id, "uid": user_id, "sid": service_id,
            "start": start_dt, "end": end_dt, "status": status
        })
        print(f"   Booked: {start_dt} ({status})")
    except Exception as e:
        # Ignore conflicts for simplicity in random generation
        pass

# Seed ~5 appointments in Jan and ~5 in Feb
print("Seeding January 2026...")
for _ in range(5):
    day = random.randint(1, 31)
    hour = random.randint(9, 17)
    dt = datetime(2026, 1, day, hour, 0, 0)
    svc_idx = random.randint(0, len(service_ids)-1)
    cust_idx = random.randint(0, len(customer_ids)-1)
    create_appointment(dt, 60, customer_ids[cust_idx], service_ids[svc_idx])

print("Seeding February 2026...")
for _ in range(5):
    day = random.randint(1, 28)
    hour = random.randint(9, 17)
    dt = datetime(2026, 2, day, hour, 0, 0)
    svc_idx = random.randint(0, len(service_ids)-1)
    cust_idx = random.randint(0, len(customer_ids)-1)
    create_appointment(dt, 60, customer_ids[cust_idx], service_ids[svc_idx])

print("\n✅ Database Seeded Successfully!")