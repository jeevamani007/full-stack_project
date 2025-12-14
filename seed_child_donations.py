"""
Script to seed initial child donation data
Run this to create sample children for donation page
"""

from database import SessionLocal, Base, engine
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Index, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime

# Define models locally to avoid import issues
class PaymentMoneyChild(Base):
    __tablename__ = "payment_money_child"
    
    id = Column(Integer, primary_key=True, index=True)
    child_id = Column(String(50), nullable=False, unique=True, index=True)
    child_name = Column(String(200), nullable=False)
    child_age = Column(Integer, nullable=False)
    child_location = Column(String(200), nullable=False)
    child_image_url = Column(String(500), nullable=True)
    donation_goal = Column(Float, nullable=False, default=0.0)
    amount_donated = Column(Float, nullable=False, default=0.0)
    donation_purpose = Column(String(500), nullable=True)
    status = Column(String(50), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

def seed_child_donations():
    """Seed initial child donation data"""
    db = SessionLocal()
    
    try:
        # Sample children data with proper images
        children_data = [
            {
                "child_id": "CHILD001",
                "child_name": "Aisha",
                "child_age": 7,
                "child_location": "Chennai, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1503454537195-1dcabb73ffb9?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 50000.0,
                "amount_donated": 12500.0,
                "donation_purpose": "School supplies and education support",
                "status": "active"
            },
            {
                "child_id": "CHILD002",
                "child_name": "Ben",
                "child_age": 9,
                "child_location": "Coimbatore, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 75000.0,
                "amount_donated": 30000.0,
                "donation_purpose": "Medical treatment and healthcare",
                "status": "active"
            },
            {
                "child_id": "CHILD003",
                "child_name": "Maria",
                "child_age": 6,
                "child_location": "Madurai, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1515488042361-ee00e0ddd4e4?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 60000.0,
                "amount_donated": 18000.0,
                "donation_purpose": "School supplies and books",
                "status": "active"
            },
            {
                "child_id": "CHILD004",
                "child_name": "Kenji",
                "child_age": 8,
                "child_location": "Salem, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 55000.0,
                "amount_donated": 22500.0,
                "donation_purpose": "Educational support and nutrition",
                "status": "active"
            },
            {
                "child_id": "CHILD005",
                "child_name": "Priya",
                "child_age": 10,
                "child_location": "Trichy, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 65000.0,
                "amount_donated": 15000.0,
                "donation_purpose": "Healthcare and medical expenses",
                "status": "active"
            },
            {
                "child_id": "CHILD006",
                "child_name": "Ravi",
                "child_age": 8,
                "child_location": "Erode, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 60000.0,
                "amount_donated": 20000.0,
                "donation_purpose": "Educational support and school fees",
                "status": "active"
            },
            {
                "child_id": "CHILD007",
                "child_name": "Sneha",
                "child_age": 9,
                "child_location": "Tirunelveli, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 70000.0,
                "amount_donated": 25000.0,
                "donation_purpose": "Medical treatment and surgery",
                "status": "active"
            },
            {
                "child_id": "CHILD008",
                "child_name": "Arjun",
                "child_age": 7,
                "child_location": "Vellore, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 55000.0,
                "amount_donated": 12000.0,
                "donation_purpose": "School supplies and uniform",
                "status": "active"
            },
            {
                "child_id": "CHILD009",
                "child_name": "Lakshmi",
                "child_age": 11,
                "child_location": "Thanjavur, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 80000.0,
                "amount_donated": 30000.0,
                "donation_purpose": "Higher education and college fees",
                "status": "active"
            },
            {
                "child_id": "CHILD010",
                "child_name": "Karthik",
                "child_age": 6,
                "child_location": "Dindigul, Tamil Nadu",
                "child_image_url": "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=400&h=400&fit=crop&crop=face&q=80",
                "donation_goal": 50000.0,
                "amount_donated": 10000.0,
                "donation_purpose": "Nutrition and healthcare support",
                "status": "active"
            }
        ]
        
        created_count = 0
        updated_count = 0
        
        # Create or update children
        for child_data in children_data:
            existing = db.query(PaymentMoneyChild).filter(
                PaymentMoneyChild.child_id == child_data["child_id"]
            ).first()
            
            if existing:
                # Update existing child with new image and details
                for key, value in child_data.items():
                    if key != "child_id":  # Don't update the ID
                        setattr(existing, key, value)
                updated_count += 1
            else:
                # Create new child
                child = PaymentMoneyChild(**child_data)
                db.add(child)
                created_count += 1
        
        db.commit()
        
        if created_count > 0:
            print(f"✓ Created {created_count} new children")
        if updated_count > 0:
            print(f"✓ Updated {updated_count} existing children")
        print(f"✓ Total: {len(children_data)} children ready for donations")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Error seeding children: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("🌱 Seeding child donation data...")
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    seed_child_donations()
    print("✅ Done!")

