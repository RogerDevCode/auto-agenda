import re

FILE_PATH = 'database/seed_master.sql'

def fix_uuid(match):
    # match.group(0) includes the quotes, e.g. 's1111...'
    content = match.group(1) # content inside quotes
    
    # Replace invalid chars with 'a'
    # s, m, r, v, p, t
    # simplistic approach: replace any non-hex char with 'a'
    # But checking if it IS a UUID structure (8-4-4-4-12)
    parts = content.split('-')
    if len(parts) == 5:
        # Check if first part has non-hex
        p1 = parts[0]
        new_p1 = ""
        for char in p1:
            if char.lower() not in "0123456789abcdef":
                new_p1 += "a"
            else:
                new_p1 += char
        
        parts[0] = new_p1
        return f"'{'-'.join(parts)}'"
    
    return f"'{content}'"

with open(FILE_PATH, 'r') as f:
    text = f.read()

# Regex to find quoted strings that look like UUIDs but might be dirty
# standard UUID: 8-4-4-4-12
# We look for something that has hyphens and is roughly that length
regex = r"'([a-z0-9]{8}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{12})'"

new_text = re.sub(regex, fix_uuid, text)

with open(FILE_PATH, 'w') as f:
    f.write(new_text)

print("Fixed UUIDs in seed_master.sql")
