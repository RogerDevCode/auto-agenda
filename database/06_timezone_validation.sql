-- ============================================================================
-- HIGH-10: Dynamic Timezone Validation
-- ============================================================================
-- Purpose: Add timezone validation and support for multiple timezones
-- ============================================================================

-- 1. Create timezone configuration table
CREATE TABLE IF NOT EXISTS timezone_config (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timezone_name VARCHAR(50) NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Populate with supported timezones
INSERT INTO timezone_config (timezone_name, display_name) VALUES
    ('America/Santiago', 'Santiago (Chile)'),
    ('America/New_York', 'New York (USA)'),
    ('America/Los_Angeles', 'Los Angeles (USA)'),
    ('America/Mexico_City', 'Ciudad de México'),
    ('America/Buenos_Aires', 'Buenos Aires (Argentina)'),
    ('America/Sao_Paulo', 'São Paulo (Brasil)'),
    ('Europe/London', 'London (UK)'),
    ('Europe/Madrid', 'Madrid (España)'),
    ('UTC', 'UTC (Universal)')
ON CONFLICT (timezone_name) DO NOTHING;

-- 3. Add default_timezone to users table
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS default_timezone VARCHAR(50) DEFAULT 'America/Santiago'
REFERENCES timezone_config(timezone_name);

-- 4. Function to validate timezone
CREATE OR REPLACE FUNCTION validate_timezone(tz TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1 FROM timezone_config 
        WHERE timezone_name = tz AND is_active = true
    );
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- 5. Add check constraint to tenants
ALTER TABLE tenants
ADD CONSTRAINT valid_timezone_check
CHECK (
    (config->>'timezone') IS NULL OR
    validate_timezone(config->>'timezone')
);

-- 6. Query to get active timezones (use in n8n)
-- This should replace the hardcoded ALLOWED_TIMEZONES array
SELECT timezone_name, display_name 
FROM timezone_config 
WHERE is_active = true
ORDER BY display_name;

-- 7. Update existing tenants to use valid timezone
UPDATE tenants
SET config = jsonb_set(
    config,
    '{timezone}',
    '"America/Santiago"'
)
WHERE config->>'timezone' IS NULL 
   OR NOT validate_timezone(config->>'timezone');

-- ============================================================================
-- Usage in n8n Availability Engine:
-- Replace hardcoded array with DB query:
-- 
-- const timezoneQuery = await postgres.query(
--   'SELECT timezone_name FROM timezone_config WHERE is_active = true'
-- );
-- const ALLOWED_TIMEZONES = timezoneQuery.map(r => r.timezone_name);
-- ============================================================================
