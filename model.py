from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Float, Date, Time, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base


class UserRegistration(Base):
    __tablename__ = "user_registrations"

    id = Column(Integer, primary_key=True, index=True)
    registration_id = Column(String(30), nullable=False, unique=True, index=True)
    full_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=True)  # Date of birth from registration
    district = Column(String(100), nullable=False)
    taluk = Column(String(100), nullable=False)
    email = Column(String(200), nullable=True)
    mobile_number = Column(String(10), nullable=False, unique=True, index=True)
    aadhar_no = Column(String(12), nullable=False, unique=True, index=True)
    login_id = Column(String(50), nullable=False, unique=True, index=True)
    password = Column(String(255), nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationships to certificate applications
    community_certificates = relationship("CommunityCertificateApplication", back_populates="user")
    obc_certificates = relationship("OBCCertificateApplication", back_populates="user")
    income_certificates = relationship("IncomeCertificateApplication", back_populates="user")
    first_graduate_certificates = relationship("FirstGraduateCertificateApplication", back_populates="user")
    nativity_certificates = relationship("NativityCertificateApplication", back_populates="user")
    birth_certificates = relationship("BirthCertificateApplication", back_populates="user")
    legal_heir_certificates = relationship("LegalHeirCertificateApplication", back_populates="user")
    voter_id_certificates = relationship("VoterIdCertificateApplication", back_populates="user")
    # Legacy relationship for backward compatibility
    certificate_applications = relationship("CertificateApplication", back_populates="user")


# Legacy table - kept for backward compatibility
class CertificateApplication(Base):
    __tablename__ = "certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)
    certificate_type = Column(String(50), nullable=False)  # community, income, etc.
    
    # Form data
    applicant_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=False)
    gender = Column(String(20), nullable=False)
    address = Column(Text, nullable=False)
    father_name = Column(String(200), nullable=True)
    mother_name = Column(String(200), nullable=True)
    
    # Income certificate specific fields
    income_amount = Column(String(50), nullable=True)  # Annual income amount
    salary_slip_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id for salary slip
    extracted_salary_amount = Column(String(50), nullable=True)  # Salary amount extracted from salary slip via OCR
    
    # Aadhaar data from uploaded document
    aadhar_file_path = Column(String(500), nullable=True)  # Local filesystem path
    aadhar_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id for Aadhaar
    aadhar_name = Column(String(200), nullable=True)
    aadhar_dob = Column(String(20), nullable=True)
    aadhar_gender = Column(String(20), nullable=True)
    extracted_aadhar_number = Column(String(12), nullable=True)  # Aadhaar number extracted from image via OCR
    
    # Verification status
    verification_status = Column(String(50), default="pending", nullable=False)  # pending, verified, rejected
    verification_notes = Column(Text, nullable=True)
    
    # Status
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, approved, rejected
    estimated_completion_days = Column(Integer, default=5, nullable=False)
    
    # Certificate image (stored in MongoDB)
    certificate_image_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id
    completion_date = Column(DateTime(timezone=True), nullable=True)  # Date when certificate is ready
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationship to user
    user = relationship("UserRegistration", back_populates="certificate_applications")


# Table 1: Community Certificate Applications
class CommunityCertificateApplication(Base):
    __tablename__ = "community_certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)  # Foreign key to user
    login_id = Column(String(50), nullable=False, index=True)
    
    # Form data
    applicant_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=False)  # Date of birth field
    gender = Column(String(20), nullable=False)
    address = Column(Text, nullable=False)
    father_name = Column(String(200), nullable=True)
    mother_name = Column(String(200), nullable=True)
    
    # Aadhaar data from uploaded document
    aadhar_file_path = Column(String(500), nullable=True)  # Local filesystem path
    aadhar_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id - CONNECTS TO MONGODB
    aadhar_name = Column(String(200), nullable=True)
    aadhar_dob = Column(String(20), nullable=True)
    aadhar_gender = Column(String(20), nullable=True)
    extracted_aadhar_number = Column(String(12), nullable=True)  # Aadhaar number extracted from image via OCR
    
    # Verification status
    verification_status = Column(String(50), default="pending", nullable=False)  # pending, verified, rejected
    verification_notes = Column(Text, nullable=True)
    
    # Status
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, approved, rejected
    estimated_completion_days = Column(Integer, default=3, nullable=False)
    
    # Certificate image (stored in MongoDB)
    certificate_image_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id - CONNECTS TO MONGODB
    completion_date = Column(DateTime(timezone=True), nullable=True)  # Date when certificate is ready
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationship to user (Foreign Key based)
    user = relationship("UserRegistration", back_populates="community_certificates")


# Table 2: OBC Certificate Applications
class OBCCertificateApplication(Base):
    __tablename__ = "obc_certificate_applications"  # djjddj

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)  # Foreign key to user
    login_id = Column(String(50), nullable=False, index=True)
    
    # Form data
    applicant_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=False)  # Date of birth field
    gender = Column(String(20), nullable=False)
    address = Column(Text, nullable=False)
    father_name = Column(String(200), nullable=True)
    mother_name = Column(String(200), nullable=True)
    
    # Aadhaar data from uploaded document
    aadhar_file_path = Column(String(500), nullable=True)  # Local filesystem path
    aadhar_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id - CONNECTS TO MONGODB
    aadhar_name = Column(String(200), nullable=True)
    aadhar_dob = Column(String(20), nullable=True)
    aadhar_gender = Column(String(20), nullable=True)
    extracted_aadhar_number = Column(String(12), nullable=True)  # Aadhaar number extracted from image via OCR
    
    # Verification status
    verification_status = Column(String(50), default="pending", nullable=False)  # pending, verified, rejected
    verification_notes = Column(Text, nullable=True)
    
    # Status
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, approved, rejected
    estimated_completion_days = Column(Integer, default=3, nullable=False)
    
    # Certificate image (stored in MongoDB)
    certificate_image_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id - CONNECTS TO MONGODB
    completion_date = Column(DateTime(timezone=True), nullable=True)  # Date when certificate is ready
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationship to user (Foreign Key based)
    user = relationship("UserRegistration", back_populates="obc_certificates")


# Table 3: Income Certificate Applications
class IncomeCertificateApplication(Base):
    __tablename__ = "income_certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)  # Foreign key to user
    login_id = Column(String(50), nullable=False, index=True)
    
    # Form data
    applicant_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=True)  # Date of birth field (optional for income certificate)
    father_name = Column(String(200), nullable=True)
    
    # Income certificate specific fields
    income_amount = Column(String(50), nullable=False)  # Annual income amount
    salary_slip_file_path = Column(String(500), nullable=True)  # Local filesystem path
    salary_slip_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id for salary slip - CONNECTS TO MONGODB
    extracted_salary_amount = Column(String(50), nullable=True)  # Salary amount extracted from salary slip via OCR
    
    # Aadhaar data from uploaded document
    aadhar_file_path = Column(String(500), nullable=True)  # Local filesystem path
    aadhar_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id for Aadhaar - CONNECTS TO MONGODB
    aadhar_name = Column(String(200), nullable=True)
    aadhar_dob = Column(String(20), nullable=True)
    extracted_aadhar_number = Column(String(12), nullable=True)  # Aadhaar number extracted from image via OCR
    
    # Verification status
    verification_status = Column(String(50), default="pending", nullable=False)  # pending, verified, rejected
    verification_notes = Column(Text, nullable=True)
    
    # Status
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, approved, rejected
    estimated_completion_days = Column(Integer, default=3, nullable=False)
    
    # Certificate image (stored in MongoDB)
    certificate_image_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id - CONNECTS TO MONGODB
    completion_date = Column(DateTime(timezone=True), nullable=True)  # Date when certificate is ready
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationship to user (Foreign Key based)
    user = relationship("UserRegistration", back_populates="income_certificates")


class BirthCertificateApplication(Base):
    __tablename__ = "birth_certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)

    applicant_name = Column(String(200), nullable=False)
    baby_name = Column(String(200), nullable=True)
    father_name = Column(String(200), nullable=True)
    mother_name = Column(String(200), nullable=True)
    date_of_birth = Column(String(20), nullable=False)
    time_of_birth = Column(String(20), nullable=False)
    gender = Column(String(20), nullable=False)
    birth_weight = Column(String(20), nullable=True)
    birth_type = Column(String(50), nullable=False)
    birth_order = Column(String(50), nullable=False)  # Twin / Single
    place_of_birth = Column(Text, nullable=False)
    hospital_name = Column(String(200), nullable=True)

    verification_status = Column(String(50), default="pending", nullable=False)
    verification_notes = Column(Text, nullable=True)
    status = Column(String(50), default="pending", nullable=False)
    estimated_completion_days = Column(Integer, default=3, nullable=False)

    certificate_image_id = Column(String(100), nullable=True, index=True)
    completion_date = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship("UserRegistration", back_populates="birth_certificates")


# Table 7: Legal Heir Certificate Applications
class LegalHeirCertificateApplication(Base):
    __tablename__ = "legal_heir_certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)

    # Deceased Person (Sethavanga) Details
    deceased_full_name = Column(String(200), nullable=False)
    deceased_age = Column(String(20), nullable=False)
    deceased_date_of_death = Column(String(20), nullable=False)
    deceased_place_of_death = Column(Text, nullable=False)
    death_certificate_file_path = Column(String(500), nullable=True)
    death_certificate_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id

    # Applicant (Apply Panra Person) Details
    applicant_full_name = Column(String(200), nullable=False)
    applicant_relationship = Column(String(100), nullable=False)  # Relationship to deceased
    applicant_age = Column(String(20), nullable=False)
    applicant_mobile_number = Column(String(10), nullable=False)
    applicant_address = Column(Text, nullable=False)
    applicant_aadhar_number = Column(String(12), nullable=False)
    applicant_aadhar_file_path = Column(String(500), nullable=True)
    applicant_aadhar_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id
    extracted_aadhar_number = Column(String(12), nullable=True)  # Aadhaar number extracted from image via OCR

    # Family Members List (stored as JSONB for flexibility)
    family_members = Column(JSONB, nullable=True)  # Array of family member objects

    # Verification status
    verification_status = Column(String(50), default="pending", nullable=False)  # pending, verified, rejected
    verification_notes = Column(Text, nullable=True)

    # Status
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, approved, rejected
    estimated_completion_days = Column(Integer, default=3, nullable=False)

    # Certificate image (stored in MongoDB)
    certificate_image_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id
    completion_date = Column(DateTime(timezone=True), nullable=True)  # Date when certificate is ready

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationship to user (Foreign Key based)
    user = relationship("UserRegistration", back_populates="legal_heir_certificates")


# Table 8: Voter ID Certificate Applications
class VoterIdCertificateApplication(Base):
    __tablename__ = "voter_id_certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)

    # Personal Information
    full_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=False)
    gender = Column(String(20), nullable=False)
    current_address = Column(Text, nullable=False)  # House/Street/Locality
    city = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    pincode = Column(String(10), nullable=False)
    email = Column(String(200), nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)  # OTP verification status

    # File uploads
    photo_file_path = Column(String(500), nullable=True)
    photo_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id
    proof_age_file_path = Column(String(500), nullable=True)
    proof_age_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id
    proof_address_file_path = Column(String(500), nullable=True)
    proof_address_mongo_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id

    # Verification status
    verification_status = Column(String(50), default="pending", nullable=False)  # pending, verified, rejected
    verification_notes = Column(Text, nullable=True)

    # Status
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, approved, rejected
    estimated_completion_days = Column(Integer, default=3, nullable=False)

    # Certificate image (stored in MongoDB)
    certificate_image_id = Column(String(100), nullable=True, index=True)  # MongoDB GridFS file_id
    completion_date = Column(DateTime(timezone=True), nullable=True)  # Date when certificate is ready

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationship to user (Foreign Key based)
    user = relationship("UserRegistration", back_populates="voter_id_certificates")











# Table: Travel (Train Routes)
class Travel(Base):
    __tablename__ = "travel"
    
    s_no = Column(Integer, primary_key=True, index=True)
    train_id = Column(String(50), nullable=False, unique=True, index=True)
    train_name = Column(String(200), nullable=False)
    place = Column(String(100), nullable=False)  # Source/From place
    reach_name = Column(String(100), nullable=False)  # Destination/To place
    move_time = Column(Time, nullable=False)  # Departure time
    reach_time = Column(Time, nullable=False)  # Arrival time

# Table: Seats Cost
class SeatsCost(Base):
    __tablename__ = "seats_cost"
    
    s_no = Column(Integer, primary_key=True, index=True)
    classes = Column(String(10), nullable=False, unique=True)  # LB, UB, MB
    amount = Column(Integer, nullable=False)  # Price in rupees

# Table: Train Seats (Availability)
# Note: This table exists in database. Using s_no as primary key per dummy.txt
# All queries use raw SQL to avoid column name issues
class TrainSeats(Base):
    __tablename__ = "train_seats"
    
    # Primary key - required by SQLAlchemy (even if we use raw SQL for queries)
    s_no = Column(Integer, primary_key=True, index=True)
    train_id = Column(String(50), nullable=False, index=True)
    train_seats = Column(JSONB, nullable=False)  # JSON object with seat numbers as keys, null/booking_id as values

# Table: Family Data (Booking Group)
class FamilyData(Base):
    __tablename__ = "family_data"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)
    train_id = Column(String(50), nullable=False, index=True)
    user_name = Column(String(100), nullable=False)
    user_email = Column(String(100), nullable=False)
    total_person = Column(JSONB, nullable=False)  # Array of person details (name, age, seat_preference, seat_number)
    booking_status = Column(String(50), default="confirmed", nullable=False)  # confirmed, waiting, cancelled
    booking_date = Column(Date, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship to user
    user = relationship("UserRegistration", foreign_keys=[user_id])
    # Relationship to user bookings
    user_bookings = relationship("UserData", back_populates="family")

# Table: User Data (Individual Booking Details)
class UserData(Base):
    __tablename__ = "user_data"
    
    id = Column(Integer, primary_key=True, index=True)
    family_data_id = Column(Integer, ForeignKey("family_data.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)
    packages = Column(Integer, nullable=False)  # Number of tickets/packages
    train_id = Column(String(50), nullable=False, index=True)
    train_name = Column(String(100), nullable=False)
    move_time = Column(Time, nullable=False)
    reach_time = Column(Time, nullable=False)
    date = Column(Date, nullable=False)
    seat_class = Column(String(10), nullable=False)  # LB, UB, MB
    seat_numbers = Column(JSONB, nullable=True)  # Array of assigned seat numbers
    total_amount = Column(Integer, nullable=False)
    mongodb_id = Column(String(100), nullable=True, index=True)  # MongoDB ticket document ID
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship to family_data
    family = relationship("FamilyData", back_populates="user_bookings")

# Table: Waiting List
class WaitingList(Base):
    __tablename__ = "waiting_list"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)
    train_id = Column(String(50), nullable=False, index=True)
    train_name = Column(String(100), nullable=False)
    user_name = Column(String(100), nullable=False)
    user_email = Column(String(100), nullable=False)
    total_person = Column(JSONB, nullable=False)  # Array of person details
    seat_class_preference = Column(String(10), nullable=False)  # LB, UB, MB, or "ANY"
    booking_date = Column(Date, nullable=False)
    waiting_number = Column(Integer, nullable=False)  # Position in waiting list
    status = Column(String(50), default="waiting", nullable=False)  # waiting, confirmed, cancelled
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship to user
    user = relationship("UserRegistration", foreign_keys=[user_id])
    
    __table_args__ = (
        Index('idx_train_date', 'train_id', 'booking_date'),
    )

# Table: Payment
class Payment(Base):
    __tablename__ = "payment"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)
    payment_id = Column(String(50), nullable=False, unique=True, index=True)  # Unique payment ID
    family_data_id = Column(Integer, ForeignKey("family_data.id"), nullable=True, index=True)  # Link to booking
    amount = Column(Integer, nullable=False)  # Payment amount in rupees
    payment_method = Column(String(50), default="dummy", nullable=False)  # dummy, upi, card, netbanking
    payment_status = Column(String(50), default="pending", nullable=False)  # pending, completed, failed, refunded
    transaction_id = Column(String(100), nullable=True)  # Transaction reference
    payment_date = Column(DateTime(timezone=True), nullable=True)  # When payment was completed
    refund_amount = Column(Integer, nullable=True)  # Refund amount if cancelled
    refund_date = Column(DateTime(timezone=True), nullable=True)  # When refund was processed
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("UserRegistration", foreign_keys=[user_id])
    family = relationship("FamilyData", foreign_keys=[family_data_id])
    
    __table_args__ = (
        Index('idx_user_payment', 'user_id', 'payment_status'),
        Index('idx_payment_date', 'payment_date'),
    ) 



# Table: Tamil Nadu Rainfall Data (Daily Scraped Data)
class RainfallData(Base):
    __tablename__ = "rainfall_data"
    
    id = Column(Integer, primary_key=True, index=True)
    scrape_date = Column(Date, nullable=False, index=True)  # Date when data was scraped
    location = Column(String(200), nullable=False, index=True)  # Location/District name
    
    # Rainfall metrics (stored as strings to handle various formats from website)
    current_monsoon_rainfall = Column(String(50), nullable=True)  # Current monsoon season rainfall
    normal_rainfall = Column(String(50), nullable=True)  # Normal rainfall for the period
    pdn = Column(String(50), nullable=True)  # Percentage Departure from Normal
    
    # Additional fields that might be in the table
    jan_rainfall = Column(String(50), nullable=True)
    feb_rainfall = Column(String(50), nullable=True)
    mar_rainfall = Column(String(50), nullable=True)
    apr_rainfall = Column(String(50), nullable=True)
    may_rainfall = Column(String(50), nullable=True)
    jun_rainfall = Column(String(50), nullable=True)
    jul_rainfall = Column(String(50), nullable=True)
    aug_rainfall = Column(String(50), nullable=True)
    sep_rainfall = Column(String(50), nullable=True)
    oct_rainfall = Column(String(50), nullable=True)
    nov_rainfall = Column(String(50), nullable=True)
    dec_rainfall = Column(String(50), nullable=True)
    
    # Raw data storage (JSON-like text for flexibility)
    raw_data = Column(Text, nullable=True)  # Store complete row data as JSON string
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Composite index for efficient queries
    __table_args__ = (
        Index('idx_scrape_date_location', 'scrape_date', 'location'),
    )


# Table: Child Donation - Payment Money Child
class PaymentMoneyChild(Base):
    __tablename__ = "payment_money_child"
    
    id = Column(Integer, primary_key=True, index=True)
    child_id = Column(String(50), nullable=False, unique=True, index=True)  # Unique child identifier
    child_name = Column(String(200), nullable=False)
    child_age = Column(Integer, nullable=False)
    child_location = Column(String(200), nullable=False)
    child_image_url = Column(String(500), nullable=True)  # Image URL/path for child
    donation_goal = Column(Float, nullable=False, default=0.0)  # Goal amount (e.g., $500)
    amount_donated = Column(Float, nullable=False, default=0.0)  # Total donated so far
    donation_purpose = Column(String(500), nullable=True)  # e.g., "School supplies", "Medical treatment"
    
    # Status
    status = Column(String(50), default="active", nullable=False)  # active, completed, closed
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationship to user donations
    donations = relationship("UserInfo", back_populates="child")


# Table: User Info - Child Donation Records
class UserInfo(Base):
    __tablename__ = "user_info"
    
    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(String(100), nullable=False, unique=True, index=True)  # Unique payment ID
    child_id = Column(String(50), ForeignKey("payment_money_child.child_id"), nullable=False, index=True)
    
    # Donor Information
    donor_name = Column(String(200), nullable=False)
    donor_email = Column(String(200), nullable=True)
    donor_phone = Column(String(20), nullable=True)
    donor_message = Column(Text, nullable=True)  # Optional message of encouragement
    
    # Payment Details
    donation_amount = Column(Float, nullable=False)  # Amount donated
    payment_method = Column(String(50), nullable=False, default="dummy")  # dummy, card, upi, etc.
    payment_status = Column(String(50), nullable=False, default="completed")  # pending, completed, failed
    transaction_id = Column(String(200), nullable=True)  # Transaction reference
    
    # Donation Type
    donation_type = Column(String(50), default="one-time", nullable=False)  # one-time, monthly
    
    # Timestamps
    donation_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationship to child
    child = relationship("PaymentMoneyChild", back_populates="donations")
    
    # Index for efficient queries
    __table_args__ = (
        Index('idx_child_donation_date', 'child_id', 'donation_date'),
    )


# Table: Food Safety Users (unique email-based)
class FoodSafetyUser(Base):
    __tablename__ = "food_safety_users"
    
    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String(200), nullable=False, unique=True, index=True)  # Unique email
    user_name = Column(String(200), nullable=False)
    user_phone = Column(String(20), nullable=True)
    is_verified = Column(Boolean, default=False, nullable=False)  # Email verification status
    verification_code = Column(String(10), nullable=True)  # OTP/verification code
    verification_code_expires = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship to issues
    issues = relationship("FoodSafetyIssue", back_populates="user")
    
    # Index for efficient queries
    __table_args__ = (
        Index('idx_food_safety_user_email', 'user_email'),
    )


# Table: Food Safety Issues
class FoodSafetyIssue(Base):
    __tablename__ = "food_safety_issues"
    
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(String(100), nullable=False, unique=True, index=True)  # Unique issue identifier
    user_email = Column(String(200), ForeignKey("food_safety_users.user_email"), nullable=False, index=True)  # Foreign key to user
    user_name = Column(String(200), nullable=False)  # User name (denormalized for quick access)
    user_phone = Column(String(20), nullable=True)  # User phone (denormalized for quick access)
    issue_area = Column(String(500), nullable=False)  # Problem/issue area name
    issue_description = Column(Text, nullable=True)  # Detailed description
    location = Column(String(500), nullable=True)  # Location/address
    
    # Image storage - MongoDB GridFS file IDs (comma-separated for multiple images)
    image_ids = Column(Text, nullable=True)  # Comma-separated MongoDB file IDs
    
    # Status tracking
    status = Column(String(50), default="pending", nullable=False)  # pending, verified, resolved, rejected
    admin_notes = Column(Text, nullable=True)  # Admin review notes
    admin_response = Column(Text, nullable=True)  # Admin response message
    
    # Email notification
    email_sent = Column(String(50), default="no", nullable=False)  # no, sent, failed
    email_sent_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationship to user
    user = relationship("FoodSafetyUser", back_populates="issues")
    
    # Index for efficient queries
    __table_args__ = (
        Index('idx_food_safety_email', 'user_email'),
        Index('idx_food_safety_status', 'status'),
        Index('idx_food_safety_created', 'created_at'),
    )


