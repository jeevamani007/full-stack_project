"""
Database Migration Script
Adds extracted_aadhar_number column to certificate_applications table

Run this script to update your database schema:
    python migration_add_extracted_aadhar.py
"""

from sqlalchemy import text
from database import engine, SessionLocal

def run_migration():
    """Add extracted_aadhar_number column to certificate_applications table"""
    
    print("🔄 Starting database migration...")
    print("Adding 'extracted_aadhar_number' column to 'certificate_applications' table...")
    
    try:
        with engine.connect() as connection:
            # Check if column already exists
            check_query = text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='certificate_applications' 
                AND column_name='extracted_aadhar_number'
            """)
            
            result = connection.execute(check_query)
            if result.fetchone():
                print("✓ Column 'extracted_aadhar_number' already exists. Migration not needed.")
                return
            
            # Add the new column
            alter_query = text("""
                ALTER TABLE certificate_applications 
                ADD COLUMN extracted_aadhar_number VARCHAR(12) NULL
            """)
            
            connection.execute(alter_query)
            connection.commit()
            
            print("✓ Migration completed successfully!")
            print("✓ Column 'extracted_aadhar_number' added to 'certificate_applications' table.")
            
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        print("Please check your database connection and try again.")
        raise

if __name__ == "__main__":
    run_migration()


