from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base


class NativityCertificateApplication(Base):
    __tablename__ = "nativity_certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)

    # Core personal details
    applicant_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=False)
    gender = Column(String(20), nullable=False)
    father_name = Column(String(200), nullable=True)
    mother_name = Column(String(200), nullable=True)
    address = Column(Text, nullable=False)
    years_lived_at_address = Column(Integer, nullable=True)  # Years lived at current address

    # Birth details
    birth_place = Column(String(200), nullable=False)
    birth_certificate_no = Column(String(100), nullable=True)  # Optional

    # Parent's native information
    father_native_place = Column(String(200), nullable=False)
    mother_native_place = Column(String(200), nullable=False)

    # Purpose of applying
    purpose_of_applying = Column(String(100), nullable=False)  # college_admission, government_job, scholarship, caste_certificate, other
    other_purpose = Column(String(200), nullable=True)  # If purpose is "other"

    # Aadhaar document
    aadhar_file_path = Column(String(500), nullable=True)
    aadhar_mongo_id = Column(String(100), nullable=True, index=True)

    # Verification + status
    verification_status = Column(String(50), default="pending", nullable=False)
    verification_notes = Column(Text, nullable=True)

    status = Column(String(50), default="pending", nullable=False)  # pending, processing, approved, rejected
    estimated_completion_days = Column(Integer, default=3, nullable=False)

    # Certificate image link
    certificate_image_id = Column(String(100), nullable=True, index=True)
    completion_date = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationship to user
    user = relationship("UserRegistration", back_populates="nativity_certificates")

