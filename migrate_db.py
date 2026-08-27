import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

db_host = os.environ.get('DB_HOST', 'localhost')
db_user = os.environ.get('DB_USER', 'root')
db_password = os.environ.get('DB_PASSWORD', '')
db_name = os.environ.get('DB_NAME', 'levelup_db')

print(f"Connecting to database '{db_name}' on '{db_host}'...")

conn = pymysql.connect(
    host=db_host,
    user=db_user,
    password=db_password,
    database=db_name,
    cursorclass=pymysql.cursors.DictCursor
)

try:
    with conn.cursor() as cursor:
        # Check and add columns to payments table
        cursor.execute("DESCRIBE payments")
        columns = [row['Field'] for row in cursor.fetchall()]
        
        if 'tournament_rank' not in columns:
            print("Adding 'tournament_rank' column to payments table...")
            cursor.execute("ALTER TABLE payments ADD COLUMN tournament_rank INT DEFAULT NULL")
            conn.commit()
            
        if 'points_earned' not in columns:
            print("Adding 'points_earned' column to payments table...")
            cursor.execute("ALTER TABLE payments ADD COLUMN points_earned INT DEFAULT 0")
            conn.commit()
            
        print("Database migration completed successfully!")
except Exception as e:
    print(f"Error during migration: {e}")
finally:
    conn.close()
