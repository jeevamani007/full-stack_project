from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base


class FirstGraduateCertificateApplication(Base):
    __tablename__ = "first_graduate_certificate_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("user_registrations.id"), nullable=False, index=True)
    login_id = Column(String(50), nullable=False, index=True)

    # Core personal details (mirrors community/OBC)
    applicant_name = Column(String(200), nullable=False)
    date_of_birth = Column(String(20), nullable=False)
    address = Column(Text, nullable=False)
    father_name = Column(String(200), nullable=True)
    mother_name = Column(String(200), nullable=True)

    # Aadhaar document
    aadhar_file_path = Column(String(500), nullable=True)
    aadhar_mongo_id = Column(String(100), nullable=True, index=True)

    # Required supporting documents for First Graduate
    ration_card_file_path = Column(String(500), nullable=True)
    ration_card_mongo_id = Column(String(100), nullable=True, index=True)

    parents_education_proof_file_path = Column(String(500), nullable=True)
    parents_education_proof_mongo_id = Column(String(100), nullable=True, index=True)

    siblings_proof_file_path = Column(String(500), nullable=True)
    siblings_proof_mongo_id = Column(String(100), nullable=True, index=True)

    tc_or_admission_proof_file_path = Column(String(500), nullable=True)
    tc_or_admission_proof_mongo_id = Column(String(100), nullable=True, index=True)

    passport_photo_file_path = Column(String(500), nullable=True)
    passport_photo_mongo_id = Column(String(100), nullable=True, index=True)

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
    user = relationship("UserRegistration", back_populates="first_graduate_certificates")


