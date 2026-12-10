import os
import mysql.connector

# Database settings come from environment variables
db_config = {
    'user': os.environ.get('DB_USER', 'admin'),
    'password': os.environ['DB_PASSWORD'],  # set DB_PASSWORD in your shell, never in code
    'host': os.environ['DB_HOST'],          # RDS endpoint
    'database': os.environ.get('DB_NAME', 'DEProjectDB'),
}

try:
    print("Attempting to connect to RDS...")
    conn = mysql.connector.connect(**db_config)
    print("✅ SUCCESS! Your EC2 is talking to your RDS Database.")
    conn.close()
except Exception as e:
    print("❌ CONNECTION FAILED!")
    print(f"Error: {e}")
