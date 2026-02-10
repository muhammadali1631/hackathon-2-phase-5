"""
Run database migration for Phase V
"""
import os
from dotenv import load_dotenv
import psycopg2

load_dotenv()

def run_migration():
    # Read migration SQL files
    migration_files = [
        'migrations/add_status_column.sql',
        'migrations/phase_v_advanced_features.sql'
    ]
    
    # Connect to database
    db_url = os.getenv('NEON_DB_URL')
    if not db_url:
        print("ERROR: NEON_DB_URL not found in .env")
        return

    print("Connecting to database...")
    conn = psycopg2.connect(db_url)
    cursor = conn.cursor()

    try:
        for migration_file in migration_files:
            print(f"Running migration: {migration_file}...")
            with open(migration_file, 'r') as f:
                migration_sql = f.read()
            cursor.execute(migration_sql)
        
        conn.commit()
        print("SUCCESS: All migrations completed successfully!")

        # Verify columns were added
        cursor.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'tasks'
            AND column_name IN ('status', 'priority', 'tags', 'due_date', 'remind_at', 'recurrence_rule')
            ORDER BY column_name;
        """)
        columns = cursor.fetchall()
        print(f"\nVerified new columns: {[col[0] for col in columns]}")

    except Exception as e:
        conn.rollback()
        print(f"ERROR: Migration failed: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    run_migration()
