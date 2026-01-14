import json
import subprocess
import os

# Map filenames to DB IDs
WORKFLOW_MAP = {
    "workflows/01_Telegram_Gateway.json": "sBzPHYWsDWMdBE3L",
    "workflows/02_Security_Firewall.json": "SJmdilLwF2IV7X9l",
    "workflows/03_Availability_Engine.json": "c7Xlz-N2aAA2YENP5nGQg",
    "workflows/04_Booking_Transaction.json": "ZjW2rAm1rMJoBLZfzKqb2"
}

def update_workflow(file_path, wf_id):
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        nodes_json = json.dumps(data.get('nodes', []))
        connections_json = json.dumps(data.get('connections', {}))
        
        # Escape single quotes for SQL
        nodes_sql = nodes_json.replace("'", "''")
        connections_sql = connections_json.replace("'", "''")
        
        sql = f"""
        UPDATE workflow_entity 
        SET nodes = '{nodes_sql}'::jsonb, 
            connections = '{connections_sql}'::jsonb,
            "updatedAt" = NOW()
        WHERE id = '{wf_id}';
        """
        
        # Run via docker exec
        cmd = [
            "docker", "exec", "-i", "n8n_postgres",
            "psql", "-U", "n8n_app", "-d", "n8n_data", "-c", sql
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ Updated {file_path} (ID: {wf_id})")
        else:
            print(f"❌ Failed to update {file_path}: {result.stderr}")

    except Exception as e:
        print(f"Error processing {file_path}: {str(e)}")

def main():
    print("Starting surgical workflow update...")
    for fpath, wfid in WORKFLOW_MAP.items():
        if os.path.exists(fpath):
            update_workflow(fpath, wfid)
        else:
            print(f"⚠️ File not found: {fpath}")
            
    # Restart n8n to pick up changes
    print("Restarting n8n container...")
    subprocess.run(["docker", "restart", "n8n"])
    print("Done.")

if __name__ == "__main__":
    main()
