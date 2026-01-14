-- ============================================================================
-- CRITICAL-06 Full Implementation: Dynamic Professional Selection
-- ============================================================================
-- Purpose: Enable multi-tenant support with dynamic professional selection
-- ============================================================================

-- 1. Add default_professional_id to users table
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS default_professional_id UUID 
REFERENCES professionals(id) ON DELETE SET NULL;

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_users_default_professional 
ON users(default_professional_id) 
WHERE default_professional_id IS NOT NULL;

-- 2. Add professional_preferences JSONB column for future extensibility
ALTER TABLE users
ADD COLUMN IF NOT EXISTS professional_preferences JSONB DEFAULT '{}'::jsonb;

-- Example preferences structure:
-- {
--   "favorite_professionals": ["uuid1", "uuid2"],
--   "last_booked_professional": "uuid",
--   "preferred_services": ["uuid1"]
-- }

-- 3. Function to get user's professional (with fallback)
CREATE OR REPLACE FUNCTION get_user_professional(
    p_telegram_id BIGINT,
    p_fallback_professional_id UUID DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
    v_professional_id UUID;
BEGIN
    -- Try to get user's default professional
    SELECT default_professional_id INTO v_professional_id
    FROM users
    WHERE telegram_id = p_telegram_id
      AND default_professional_id IS NOT NULL;
    
    -- If not found, use fallback or first active professional
    IF v_professional_id IS NULL THEN
        IF p_fallback_professional_id IS NOT NULL THEN
            v_professional_id := p_fallback_professional_id;
        ELSE
            -- Get first active professional (ordered by creation)
            SELECT id INTO v_professional_id
            FROM professionals
            WHERE deleted_at IS NULL
              AND public_booking_enabled = true
            ORDER BY created_at
            LIMIT 1;
        END IF;
    END IF;
    
    RETURN v_professional_id;
END;
$$ LANGUAGE plpgsql STABLE;

-- 4. Seed default professionals for existing users
-- (Run this after adding the column)
UPDATE users u
SET default_professional_id = (
    SELECT id FROM professionals 
    WHERE deleted_at IS NULL 
    ORDER BY created_at 
    LIMIT 1
)
WHERE default_professional_id IS NULL;

-- 5. Example query for n8n (replaces hardcoded ID)
-- Use this in "Postgres: Get User ID" node:
SELECT 
    u.id,
    u.telegram_id,
    u.name,
    COALESCE(
        u.default_professional_id,
        (SELECT id FROM professionals WHERE deleted_at IS NULL LIMIT 1)
    ) as professional_id
FROM users u
WHERE u.telegram_id = $1::bigint;

-- 6. Update professional preferences when user books
CREATE OR REPLACE FUNCTION update_user_professional_preference(
    p_user_id UUID,
    p_professional_id UUID
)
RETURNS VOID AS $$
BEGIN
    UPDATE users
    SET 
        default_professional_id = p_professional_id,
        professional_preferences = jsonb_set(
            COALESCE(professional_preferences, '{}'::jsonb),
            '{last_booked_professional}',
            to_jsonb(p_professional_id::text)
        )
    WHERE id = p_user_id;
END;
$$ LANGUAGE plpgsql;

-- 7. Trigger to auto-update on booking
CREATE OR REPLACE FUNCTION trg_update_user_professional()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM update_user_professional_preference(NEW.user_id, NEW.professional_id);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_after_booking_update_professional ON appointments;
CREATE TRIGGER trg_after_booking_update_professional
    AFTER INSERT ON appointments
    FOR EACH ROW
    WHEN (NEW.status = 'confirmed')
    EXECUTE FUNCTION trg_update_user_professional();

-- ============================================================================
-- Usage in n8n workflows:
-- 
-- 1. Update "Postgres: Get User ID" query to include professional_id
-- 2. Update "Code: Prep Availability" to use user.professional_id
-- 3. Update "Code: Process Callback" to use user.professional_id
-- 
-- Example JavaScript in n8n:
-- const user = $('Postgres: Get User ID').first().json;
-- const PROFESSIONAL_ID = user.professional_id;
-- ============================================================================
