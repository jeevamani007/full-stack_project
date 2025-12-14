"""
Database Migration Script - Create Separate Certificate Tables
This script creates 3 separate tables for certificate applications:
1. community_certificate_applications
2. obc_certificate_applications  
3. income_certificate_applications

Each table connects to:
- PostgreSQL: user_registrations (via Foreign Key user_id)
- MongoDB: GridFS (via aadhar_mongo_id, salary_slip_mongo_id, certificate_image_id)
"""

from database import engine, Base
from model import (
    UserRegistration,
    CertificateApplication,  # Legacy table (already exists)
    CommunityCertificateApplication,  # New table 1
    OBCCertificateApplication,  # New table 2
    IncomeCertificateApplication  # New table 3
)

def create_all_tables():
    """Create all database tables"""
    print("🔄 Creating database tables...")
    print("   - user_registrations (already exists)")
    print("   - certificate_applications (legacy, already exists)")
    print("   - community_certificate_applications (NEW)")
    print("   - obc_certificate_applications (NEW)")
    print("   - income_certificate_applications (NEW)")
    
    try:
        # Create all tables defined in models
        Base.metadata.create_all(bind=engine)
        print("✅ All tables created successfully!")
        print("\n📊 Table Structure:")
        print("   1. community_certificate_applications")
        print("      - Foreign Key: user_id → user_registrations.id")
        print("      - MongoDB: aadhar_mongo_id, certificate_image_id")
        print("   2. obc_certificate_applications")
        print("      - Foreign Key: user_id → user_registrations.id")
        print("      - MongoDB: aadhar_mongo_id, certificate_image_id")
        print("   3. income_certificate_applications")
        print("      - Foreign Key: user_id → user_registrations.id")
        print("      - MongoDB: aadhar_mongo_id, salary_slip_mongo_id, certificate_image_id")
        print("      - Includes: date_of_birth field")
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        raise

if __name__ == "__main__":
    create_all_tables()

