import json
import sys
import os

def validate_json(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' not found.")
        sys.exit(1)

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            json.load(f)
        print(f"✅ Valid JSON: {file_path}")
        sys.exit(0)
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in '{file_path}':")
        print(f"   Line {e.lineno}, Column {e.colno}: {e.msg}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading '{file_path}': {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 validate_json.py <file_path>")
        sys.exit(1)
    
    validate_json(sys.argv[1])
