"""
Database Migration Script
Adds refund_amount and refund_date columns to payment table

Run this script to update your database schema:
    python migration_add_refund_columns.py
"""

from sqlalchemy import text
from database import engine,SessionLocal

def run_migration():
    """Add refund_amount and refund_date columns to payment table"""
    
    print("🔄 Starting database migration...")
    print("Adding 'refund_amount' and 'refund_date' columns to 'payment' table...")
    
    try:
        with engine.connect() as connection:
            # Check if columns already exist
            check_query = text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='payment' 
                AND column_name IN ('refund_amount', 'refund_date')
            """)
            
            result = connection.execute(check_query)
            existing_columns = [row[0] for row in result.fetchall()]
            
            # Add refund_amount if it doesn't exist
            if 'refund_amount' not in existing_columns:
                alter_query1 = text("""
                    ALTER TABLE payment 
                    ADD COLUMN refund_amount INTEGER NULL
                """)
                connection.execute(alter_query1)
                print("✓ Column 'refund_amount' added successfully.")
            else:
                print("✓ Column 'refund_amount' already exists. Skipping.")
            
            # Add refund_date if it doesn't exist
            if 'refund_date' not in existing_columns:
                alter_query2 = text("""
                    ALTER TABLE payment 
                    ADD COLUMN refund_date TIMESTAMP WITH TIME ZONE NULL
                """)
                connection.execute(alter_query2)
                print("✓ Column 'refund_date' added successfully.")
            else:
                print("✓ Column 'refund_date' already exists. Skipping.")
            
            connection.commit()
            print("✓ Migration completed successfully!")
            
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        print("Please check your database connection and try again.")
        raise

if __name__ == "__main__":
    run_migration()

