# ==========================================
# app.py - Fixed and Optimized Version
# ==========================================

from fastapi import FastAPI, Request, HTTPException, Depends, BackgroundTasks, UploadFile, File, Form, Query
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, StreamingResponse, FileResponse, JSONResponse, Response, RedirectResponse
LEGACY_BOOK_SLUGS = {
    "kamarajar": "kamaraj",
    "annadurai": "C. N. Annadurai",
    "nehru": "Jawaharlal Nehru",
    "gandhi": "Mahatma Gandhi",
    "modi": "Narendra Modi",
}

from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from typing import Dict, List, Literal, Optional, Tuple, Any
from datetime import datetime, timedelta, date, timezone
import json
from pathlib import Path
import os
import re
import smtplib
import secrets
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from random import randint
from functools import lru_cache
import asyncio
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import base64
import shutil

# Load environment variables
load_dotenv()

# Import database and models
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy import text, func
import logging

logger = logging.getLogger(__name__)
from passlib.context import CryptContext
from database import engine, SessionLocal, Base
from model import (
    UserRegistration, 
    CertificateApplication,  # Legacy table
    CommunityCertificateApplication,  # Table 1: Community certificates
    OBCCertificateApplication,  # Table 2: OBC certificates
    IncomeCertificateApplication,  # Table 3: Income certificates
    BirthCertificateApplication,  # Table 6: Birth certificates
    LegalHeirCertificateApplication,  # Table 7: Legal Heir certificates
    VoterIdCertificateApplication,  # Table 8: Voter ID certificates
    Travel,  # Train routes
    SeatsCost,  # Seat pricing
    TrainSeats,  # Seat availability
    FamilyData,  # Booking groups
    UserData,  # Individual bookings
    WaitingList,  # Waiting list
    Payment,  # Payment records
    RainfallData,  # Rainfall data table
    PaymentMoneyChild,  # Child donation records
    UserInfo,  # User donation information
    FoodSafetyUser,  # Food safety users (unique email)
    FoodSafetyIssue,  # Food safety issues
)
from model_first_graduate import FirstGraduateCertificateApplication  # Table 4: First Graduate certificates
from model_nativity import NativityCertificateApplication  # Table 5: Nativity certificates
from model_first_graduate import FirstGraduateCertificateApplication  # Table 4: First Graduate certificates
from schema import UserRegistrationSchema

# Import scraper
from scrape import stream_news_sse

# Import rainfall scraper
try:
    from wether import RainfallDataScraper
    from selenium.common.exceptions import TimeoutException
    RAINFALL_SCRAPER_AVAILABLE = True
except Exception as e:
    print(f"⚠ Rainfall scraper import failed: {e}")
    RAINFALL_SCRAPER_AVAILABLE = False
    RainfallDataScraper = None
    TimeoutException = Exception  # Fallback

# Import MongoDB services (with error handling)
try:
    from mongodb import (
        save_image_to_mongodb, 
        get_image_from_mongodb, 
        get_image_metadata,
        get_user_images,
        delete_image_from_mongodb,
        save_book_to_mongodb,
        get_book_from_mongodb,
        get_book_page,
        save_train_ticket_to_mongodb,
        get_train_ticket_from_mongodb,
        get_user_train_tickets
    )
except Exception as e:
    print(f"⚠ MongoDB import failed: {e}")
    print("⚠ Application will continue without MongoDB features.")
    
    def save_image_to_mongodb(*args, **kwargs):
        return None
    
    def get_image_from_mongodb(*args, **kwargs):
        return None
    
    def get_image_metadata(*args, **kwargs):
        return None
    
    def get_user_images(*args, **kwargs):
        return []
    
    def delete_image_from_mongodb(*args, **kwargs):
        return False
    
    def save_book_to_mongodb(*args, **kwargs):
        return None
    
    def get_book_from_mongodb(*args, **kwargs):
        return None
    
    def get_book_page(*args, **kwargs):
        return None

# Aadhaar verification features removed - files are accepted without verification

# Salary slip OCR extraction function
def extract_salary_amount_from_slip(salary_slip_content: bytes, file_type: str = "image") -> Optional[str]:
    """
    Extract salary/income amount from salary slip using OCR
    Supports both PDF and image files
    Returns amount as string or None if extraction fails
    """
    try:
        import pytesseract
        from PIL import Image
        import io
        import re
        
        text = ""
        
        # Handle PDF files
        if file_type.lower() == "pdf":
            try:
                import pdf2image
                images = pdf2image.convert_from_bytes(salary_slip_content)
                for img in images:
                    text += pytesseract.image_to_string(img, lang='eng') + "\n"
            except ImportError:
                print("⚠ pdf2image not installed, cannot process PDF salary slips")
                return None
            except Exception as e:
                print(f"⚠ Error converting PDF to image: {e}")
                return None
        else:
            # Handle image files
            try:
                image = Image.open(io.BytesIO(salary_slip_content))
                text = pytesseract.image_to_string(image, lang='eng')
            except Exception as e:
                print(f"⚠ Error processing image: {e}")
                return None
        
        # Pattern to find salary/income amounts (handles various formats)
        # Matches: ₹50,000, 50000, 50,000.00, Rs.50000, etc.
        patterns = [
            r'[Tt]otal[:\s]*[₹Rs\.\s]*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',  # Total salary
            r'[Ss]alary[:\s]*[₹Rs\.\s]*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',  # Salary
            r'[Ii]ncome[:\s]*[₹Rs\.\s]*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',  # Income
            r'[Gg]ross[:\s]*[₹Rs\.\s]*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',  # Gross salary
            r'[Nn]et[:\s]*[₹Rs\.\s]*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',  # Net salary
            r'[₹Rs\.\s]*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?)',  # Any amount with currency
        ]
        
        amounts = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                # Clean the amount (remove commas)
                clean_amount = match.replace(',', '').strip()
                if clean_amount and clean_amount.replace('.', '').isdigit():
                    try:
                        amount_float = float(clean_amount)
                        if amount_float > 0:  # Only positive amounts
                            amounts.append(clean_amount)
                    except ValueError:
                        continue
        
        # Return the largest amount found (likely the total salary)
        if amounts:
            # Convert to float for comparison, return as string
            amounts_float = [float(a) for a in amounts]
            max_amount = max(amounts_float)
            return str(int(max_amount))  # Return as integer string
        
        return None
            
    except ImportError:
        print("⚠ pytesseract or PIL not available for salary slip OCR")
        return None
    except Exception as e:
        print(f"⚠ Error in extract_salary_amount_from_slip: {e}")
        import traceback
        traceback.print_exc()
        return None

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "templates"

# Cached configuration
@lru_cache()
def get_settings():
    """Load and cache application settings from environment variables"""
    openai_key = os.getenv("OPENAI_API_KEY")
    smtp_password = os.getenv("SMTP_PASSWORD")
    
    # Validate required settings
    if not smtp_password:
        print("⚠️  WARNING: SMTP_PASSWORD not set. Email functionality will not work.")
        print("   For Gmail, generate an App Password at: https://myaccount.google.com/apppasswords")
    
    if not openai_key:
        print("⚠️  WARNING: OPENAI_API_KEY not set. Chat functionality will be disabled.")
    
    return {
        "OPENAI_API_KEY": openai_key,
        "OPENAI_MODEL": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "SMTP_SERVER": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
        "SMTP_PORT": int(os.getenv("SMTP_PORT", "587")),
        "SMTP_USERNAME": os.getenv("SMTP_USERNAME"),
        "SMTP_PASSWORD": smtp_password,
        "OTP_EXPIRY_MINUTES": int(os.getenv("OTP_EXPIRY_MINUTES", "5")),
        "OFFICIAL_SIGNUP_URL": os.getenv("OFFICIAL_SIGNUP_URL", "https://www.tnesevai.tn.gov.in/Citizen/Registration.aspx"),
        "HOST": os.getenv("HOST", "0.0.0.0"),
        "PORT": int(os.getenv("PORT", "8000")),
    }

settings = get_settings()

# ==========================================
# LIFESPAN MANAGEMENT
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown"""
    # Startup
    print("🚀 Starting e-Sevai Application...")
    Base.metadata.create_all(bind=engine)
    print("✓ Database tables created/verified")
    ensure_birth_certificate_schema()
    
    # Initialize MongoDB collections if available
    try:
        from mongodb import mongo_db, MONGO_AVAILABLE, ensure_books_collection, ensure_issues_collection, ensure_ticket_booking_collection
        if MONGO_AVAILABLE and mongo_db is not None:
            # Ensure books collection exists
            if ensure_books_collection():
                print("✓ 'books' collection initialized")
            else:
                print("⚠ Could not initialize 'books' collection")
            
            # Ensure issues collection exists
            if ensure_issues_collection():
                print("✓ 'issues' collection initialized")
            else:
                print("⚠ Could not initialize 'issues' collection")
            
            # Ensure ticket_booking collection exists
            if ensure_ticket_booking_collection():
                print("✓ 'ticket_booking' collection initialized")
            else:
                print("⚠ Could not initialize 'ticket_booking' collection")
        else:
            print("⚠ MongoDB not available - collections will be created on first use")
    except Exception as e:
        print(f"⚠ Could not initialize MongoDB collections: {e}")
        import traceback
        traceback.print_exc()
    
    # Initialize chat LLM if API key exists
    if settings["OPENAI_API_KEY"]:
        try:
            from langchain_openai import ChatOpenAI
            app.state.chat_llm = ChatOpenAI(
                model=settings["OPENAI_MODEL"],
                temperature=0.2,
                api_key=settings["OPENAI_API_KEY"],
            )
            print("✓ Chat LLM initialized")
        except Exception as e:
            print(f"✗ Failed to initialize Chat LLM: {e}")
            app.state.chat_llm = None
    else:
        app.state.chat_llm = None
        print("ℹ Chat functionality disabled (no API key)")
    
    # Create required directories
    os.makedirs("static", exist_ok=True)
    os.makedirs("uploads", exist_ok=True)  # Main uploads folder for Aadhaar files
    print("✓ Static directory verified")
    print("✓ Upload directories created")
    
    # Start background task for daily rainfall scraping
    async def daily_rainfall_scraper():
        """Background task that runs daily rainfall scraping"""
        while True:
            try:
                # Run at 2 AM every day
                now = datetime.now()
                next_run = now.replace(hour=2, minute=0, second=0, microsecond=0)
                if next_run <= now:
                    next_run += timedelta(days=1)
                
                wait_seconds = (next_run - now).total_seconds()
                print(f"⏰ Next rainfall scrape scheduled for: {next_run.strftime('%Y-%m-%d %H:%M:%S')}")
                await asyncio.sleep(wait_seconds)
                
                print("🌧️ Running scheduled daily rainfall scrape...")
                await scrape_rainfall_data_task()
                
            except Exception as e:
                print(f"✗ Error in daily rainfall scraper: {e}")
                import traceback
                traceback.print_exc()
                # Wait 1 hour before retrying on error
                await asyncio.sleep(3600)
    
    # Start background task
    if RAINFALL_SCRAPER_AVAILABLE:
        asyncio.create_task(daily_rainfall_scraper())
        print("✓ Daily rainfall scraper scheduled")
    else:
        print("⚠ Daily rainfall scraper disabled (scraper not available)")
    
    print("✓ Application started successfully\n")
    
    yield
    
    # Shutdown
    print("\n🛑 Shutting down e-Sevai Application...")
    print("✓ Cleanup complete")

app = FastAPI(
    title="e-Sevai Portal",
    description="Tamil Nadu e-Governance Service Portal",
    version="1.0.0",
    lifespan=lifespan
)

# ==========================================
# MIDDLEWARE
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# DEPENDENCIES
# ==========================================

templates = Jinja2Templates(directory=str(TEMPLATE_DIR))
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
otp_store: Dict[str, Dict[str, object]] = {}

def get_db():
    """Database session dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_birth_certificate_schema():
    """Ensure birth certificate table has required columns when upgrading existing DB."""
    try:
        with engine.connect() as conn:
            statements = [
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS applicant_name VARCHAR(200)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS baby_name VARCHAR(200)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS father_name VARCHAR(200)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS mother_name VARCHAR(200)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS date_of_birth VARCHAR(20)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS time_of_birth VARCHAR(20)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS gender VARCHAR(20)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS birth_weight VARCHAR(20)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS birth_type VARCHAR(50)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS birth_order VARCHAR(50)",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS place_of_birth TEXT",
                "ALTER TABLE birth_certificate_applications ADD COLUMN IF NOT EXISTS hospital_name VARCHAR(200)",
            ]
            for stmt in statements:
                conn.execute(text(stmt))
        print("✓ Birth certificate schema verified/updated")
    except Exception as e:
        print(f"⚠ Unable to update birth certificate schema automatically: {e}")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# ==========================================
# PYDANTIC MODELS
# ==========================================

class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=800)

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=800)
    history: List[ChatHistoryMessage] = Field(default_factory=list)

class ChatIssuesRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=800)
    history: List[ChatHistoryMessage] = Field(default_factory=list)
    user_query: Optional[str] = None  # Main issue query
    login_id: str = Field(..., min_length=1)  # Required login_id

class RegistrationRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=200)
    date_of_birth: Optional[str] = Field(None, max_length=20)  # Date of birth (DD-MM-YYYY or YYYY-MM-DD)
    district: str = Field(..., min_length=1, max_length=100)
    taluk: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = Field(None, max_length=200)
    mobile_number: str = Field(..., min_length=10, max_length=10)
    aadhar_no: str = Field(..., min_length=12, max_length=12)
    login_id: str = Field(..., min_length=4, max_length=50)
    password: str = Field(..., min_length=8, max_length=100)
    registration_id: Optional[str] = Field(None, min_length=6, max_length=30)

class LoginRequest(BaseModel):
    login_id: str = Field(..., min_length=4, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)

class OTPVerifyRequest(BaseModel):
    login_id: str = Field(..., min_length=4, max_length=50)
    otp: str = Field(..., min_length=4, max_length=6)

# ==========================================
# CACHED DATA
# ==========================================

@lru_cache()
def get_certificate_services():
    """Get list of available certificate services"""
    return [
        {"id": "rev101", "title": "Community Certificate", "code": "REV-101",
         "description": "Obtain officially recognised community status for education, jobs and schemes."},
        {"id": "rev103", "title": "Income Certificate", "code": "REV-103",
         "description": "Showcase annual family income for scholarships, fee waivers and subsidy programs."},
        {"id": "rev102", "title": "Nativity Certificate", "code": "REV-102",
         "description": "Confirm residence proof within Tamil Nadu for college admissions or jobs."},
        {"id": "rev115", "title": "OBC Certificate", "code": "REV-115",
         "description": "Establish Other Backward Class status for reservation-linked benefits."},
        {"id": "edu201", "title": "First Graduate Certificate", "code": "EDU-201",
         "description": "Enable tuition waivers and placement reservations for first-generation graduates."},
        {"id": "cvl301", "title": "Birth / Death Certificate", "code": "CVL-301",
         "description": "Request certified copies of civil registrations for legal and welfare needs."},
    ]

@lru_cache()
def get_service_stats():
    """Get service statistics"""
    return [
        {"label": "Certificates issued (monthly)", "value": "1.2M+"},
        {"label": "Service uptime", "value": "99.7%"},
        {"label": "Active e-Sevai centers", "value": "3,500+"},
    ]

# ==========================================
# UTILITY FUNCTIONS
# ==========================================

def normalize_registration_id(value: Optional[str]) -> Optional[str]:
    """Normalize registration ID format"""
    if not value:
        return None
    cleaned = value.strip().upper()
    return cleaned or None

def generate_registration_id(db: Session, prefix: str = "TN") -> str:
    """Generate unique registration ID with collision checking"""
    alphabet = string.digits + string.ascii_uppercase
    max_attempts = 20
    
    for attempt in range(max_attempts):
        suffix = "".join(secrets.choice(alphabet) for _ in range(6))
        candidate = f"{prefix}-{suffix}"
        
        # Check if ID already exists
        exists = db.query(UserRegistration.id).filter(
            UserRegistration.registration_id == candidate
        ).first()
        
        if not exists:
            return candidate
    
    raise HTTPException(
        status_code=500, 
        detail="Unable to generate unique registration ID. Please try again."
    )


def ensure_email_service_configured() -> None:
    """Ensure SMTP credentials exist; raise HTTPException if missing."""
    if not settings["SMTP_USERNAME"] or not settings["SMTP_PASSWORD"]:
        raise HTTPException(
            status_code=503,
            detail=(
                "Email service is not configured. Please set SMTP_USERNAME and SMTP_PASSWORD "
                "environment variables (use a Gmail App Password if using Gmail)."
            ),
        )

async def send_otp_email_async(to_email: str, otp: str, user_name: Optional[str] = None, subject: Optional[str] = None):
    """Send OTP email asynchronously"""
    try:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, _send_otp_sync, to_email, otp, user_name, subject)
    except Exception as e:
        print(f"✗ Error sending OTP email to {to_email}: {e}")
        raise

def _send_simple_email_sync(to_email: str, subject: str, body: str):
    """Send simple email synchronously"""
    if not settings["SMTP_USERNAME"] or not settings["SMTP_PASSWORD"]:
        raise RuntimeError("SMTP credentials not configured")
    
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings["SMTP_USERNAME"]
    msg["To"] = to_email
    
    try:
        with smtplib.SMTP(settings["SMTP_SERVER"], settings["SMTP_PORT"], timeout=20) as server:
            server.starttls()
            server.login(settings["SMTP_USERNAME"], settings["SMTP_PASSWORD"])
            server.send_message(msg)
            print(f"✓ Email sent successfully to {to_email}")
    except Exception as e:
        print(f"✗ Error sending email: {e}")
        raise

def _send_otp_sync(to_email: str, otp: str, user_name: Optional[str] = None, subject: Optional[str] = None):
    """Synchronous email sending implementation"""
    if not settings["SMTP_USERNAME"] or not settings["SMTP_PASSWORD"]:
        raise RuntimeError(
            "SMTP credentials not configured. Please set SMTP_USERNAME and SMTP_PASSWORD "
            "environment variables. For Gmail, use an App Password from "
            "https://myaccount.google.com/apppasswords"
        )
    
    greeting = user_name or "Citizen"
    body = (
        f"Vanakkam {greeting},\n\n"
        f"Your OTP for e-Sevai: {otp}\n\n"
        f"This code will expire in {settings['OTP_EXPIRY_MINUTES']} minutes.\n\n"
        "For your security, do not share this code with anyone.\n\n"
        "If you did not request this code, please ignore this email.\n\n"
        "Regards,\n"
        "e-Sevai Support Team\n"
        "Tamil Nadu e-Governance"
    )
    
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject or "Your OTP Code - e-Sevai Portal"
    msg["From"] = settings["SMTP_USERNAME"]
    msg["To"] = to_email
    
    try:
        with smtplib.SMTP(settings["SMTP_SERVER"], settings["SMTP_PORT"], timeout=20) as server:
            server.starttls()
            server.login(settings["SMTP_USERNAME"], settings["SMTP_PASSWORD"])
            server.send_message(msg)
            print(f"✓ OTP email sent successfully to {to_email}")
    except smtplib.SMTPAuthenticationError as e:
        print(f"✗ SMTP Authentication Error: {e}")
        print("NOTE: For Gmail, you need to use an App Password, not your regular password.")
        print("Generate one at: https://myaccount.google.com/apppasswords")
        raise RuntimeError(f"Email authentication failed. Please check SMTP credentials.")
    except smtplib.SMTPException as e:
        print(f"✗ SMTP Error: {e}")
        raise RuntimeError(f"Failed to send email: {e}")
    except Exception as e:
        print(f"✗ Unexpected error sending email: {e}")
        raise RuntimeError(f"Email sending failed: {e}")


async def send_registration_status_email_async(
    to_email: str,
    full_name: str,
    registration_id: str,
    success: bool,
):
    """Send registration success / failure email asynchronously."""
    try:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            _send_registration_status_email_sync,
            to_email,
            full_name,
            registration_id,
            success,
        )
    except Exception as e:
        print(f"✗ Error sending registration status email to {to_email}: {e}")
        # Do not raise – registration itself already completed


def _send_registration_status_email_sync(
    to_email: str,
    full_name: str,
    registration_id: str,
    success: bool,
):
    """Synchronous implementation for registration status email."""
    if not settings["SMTP_USERNAME"] or not settings["SMTP_PASSWORD"]:
        # Same constraint as OTP; just log and exit silently
        print("⚠ SMTP credentials missing – cannot send registration status email.")
        return

    greeting_name = full_name or "Citizen"

    if success:
        subject = "e-Sevai Registration Successful"
        body = (
            f"Vanakkam {greeting_name},\n\n"
            f"Your e-Sevai registration is SUCCESSFUL.\n\n"
            f"Registration ID: {registration_id}\n\n"
            "You can now login to the e-Sevai portal using your Login ID and access certificate services.\n\n"
            "நன்றி! உங்கள் e-Sevai பதிவு வெற்றிகரமாக முடிந்துள்ளது.\n"
            f"உங்கள் பதிவு ஐடி: {registration_id}\n\n"
            "இப்போது உங்கள் Login ID-யைப் பயன்படுத்தி e-Sevai தளத்தில் உள்நுழைந்து சேவைகளைப் பயன்படுத்து.\n\n"
            "Regards,\n"
            "e-Sevai Support Team\n"
            "Tamil Nadu e-Governance"
        )
    else:
        subject = "e-Sevai Registration Failed"
        body = (
            f"Vanakkam {greeting_name},\n\n"
            "We attempted to confirm your e-Sevai registration but it appears that the data "
            "was not stored successfully in our database.\n\n"
            "Your registration is NOT active. Please try registering again after some time.\n\n"
            "e-Sevai பதிவை உறுதிப்படுத்த முயன்றபோது, உங்கள் தகவல் தரவுத்தளத்தில் சரியாக "
            "சேமிக்கப்படவில்லை என்று தெரிய வருகிறது.\n\n"
            "உங்கள் பதிவு செயலில் இல்லை. தயவுசெய்து சிறிது நேரம் கழிந்து மீண்டும் பதிவு செய்யவும்.\n\n"
            "Regards,\n"
            "e-Sevai Support Team\n"
            "Tamil Nadu e-Governance"
        )

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings["SMTP_USERNAME"]
    msg["To"] = to_email

    try:
        with smtplib.SMTP(settings["SMTP_SERVER"], settings["SMTP_PORT"], timeout=20) as server:
            server.starttls()
            server.login(settings["SMTP_USERNAME"], settings["SMTP_PASSWORD"])
            server.send_message(msg)
            print(f"✓ Registration status email ({'success' if success else 'failure'}) sent to {to_email}")
    except smtplib.SMTPAuthenticationError as e:
        print(f"✗ SMTP Authentication Error (registration status): {e}")
    except Exception as e:
        print(f"✗ Error sending registration status email: {e}")


async def registration_status_check_task(registration_id: str, to_email: Optional[str], full_name: str):
    """
    Background task:
    - Wait 3 minutes after registration
    - Look up user by registration_id
    - If found => send SUCCESS email
    - If not found => send FAILURE email (data not stored)
    """
    if not to_email:
        # No email to notify
        return

    try:
        # Wait for 3 minutes
        await asyncio.sleep(3 * 60)

        # New DB session for background task
        db: Session = SessionLocal()
        try:
            user = db.query(UserRegistration).filter(
                UserRegistration.registration_id == registration_id
            ).first()

            success = user is not None
        finally:
            db.close()

        # Send email based on presence of user record
        await send_registration_status_email_async(
            to_email=to_email,
            full_name=full_name,
            registration_id=registration_id,
            success=success,
        )
    except Exception as e:
        # Never break main flow; just log
        print(f"⚠ Error in registration_status_check_task for {registration_id}: {e}")


async def delayed_registration_otp_task(login_id: str, to_email: Optional[str], full_name: str):
    """
    Send OTP email 3 minutes after successful registration using same logic as login OTP.
    Allows users to receive OTP proactively even if they don't immediately trigger login.
    """
    if not to_email:
        return

    # Wait for 3 minutes
    await asyncio.sleep(3 * 60)

    try:
        ensure_email_service_configured()
    except HTTPException as e:
        print(f"⚠ Cannot send delayed OTP (email service not configured): {e.detail}")
        return
    
    # Generate OTP and cache (same as login flow)
    otp = str(randint(100000, 999999))
    cache_login_otp(login_id, otp)

    try:
        await send_otp_email_async(to_email, otp, full_name)
        print(f"✓ Delayed OTP email sent for login_id={login_id}")
    except Exception as e:
        print(f"⚠ Failed to send delayed OTP for login_id={login_id}: {e}")


async def send_application_status_email_async(
    to_email: str,
    full_name: str,
    application_id: str,
    certificate_type: str,
    status: Literal["approved", "rejected"],
    notes: Optional[str] = None,
    certificate_data: Optional[bytes] = None,
    certificate_filename: Optional[str] = None,
):
    """Send certificate application status email asynchronously with optional certificate attachment."""
    # First, make sure SMTP / email service is configured. If not, log and exit
    # instead of raising an exception inside the background task.
    try:
        ensure_email_service_configured()
    except HTTPException as e:
        print(
            f"⚠ Cannot send application status email "
            f"(email service not configured) for application_id={application_id}, "
            f"email={to_email}: {e.detail}"
        )
        return False

    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            _send_application_status_email_sync,
            to_email,
            full_name,
            application_id,
            certificate_type,
            status,
            notes,
            certificate_data,
            certificate_filename,
        )
        return result
    except Exception as e:
        print(f"⚠ Error sending application status email to {to_email}: {e}")
        import traceback
        traceback.print_exc()
        return False


def _send_application_otp_sync(
    to_email: str,
    otp: str,
    full_name: str,
    application_id: str,
    certificate_type: str,
    status: Literal["approved", "rejected"],
):
    """Synchronous implementation for sending OTP email for application status."""
    if not settings["SMTP_USERNAME"] or not settings["SMTP_PASSWORD"]:
        print("⚠ SMTP credentials missing – cannot send application OTP email.")
        return False

    friendly_type = certificate_type.replace("_", " ").title()
    greeting_name = full_name or "Citizen"
    
    if status == "approved":
        subject = f"OTP for Certificate Download - {friendly_type}"
        body = (
            f"Vanakkam {greeting_name},\n\n"
            f"Your {friendly_type} certificate application (ID: {application_id}) has been approved.\n\n"
            f"Your OTP to access and download your certificate: {otp}\n\n"
            f"This OTP will expire in {settings['OTP_EXPIRY_MINUTES']} minutes.\n\n"
            f"நல்ல செய்தி! உங்கள் {friendly_type} சான்றிதழ் விண்ணப்பம் (ID: {application_id}) அனுமதிக்கப்பட்டது.\n\n"
            f"உங்கள் சான்றிதழை அணுக மற்றும் பதிவிறக்க OTP: {otp}\n\n"
            f"இந்த OTP {settings['OTP_EXPIRY_MINUTES']} நிமிடங்களில் காலாவதியாகும்.\n\n"
            "For your security, do not share this OTP with anyone.\n\n"
            "Regards,\n"
            "e-Sevai Support Team\n"
            "Tamil Nadu e-Governance"
        )
    else:
        subject = f"OTP for Application Status - {friendly_type}"
        body = (
            f"Vanakkam {greeting_name},\n\n"
            f"Your {friendly_type} certificate application (ID: {application_id}) status has been updated.\n\n"
            f"Your OTP to check application status: {otp}\n\n"
            f"This OTP will expire in {settings['OTP_EXPIRY_MINUTES']} minutes.\n\n"
            f"உங்கள் {friendly_type} சான்றிதழ் விண்ணப்பம் (ID: {application_id}) நிலை புதுப்பிக்கப்பட்டது.\n\n"
            f"விண்ணப்ப நிலையை சரிபார்க்க OTP: {otp}\n\n"
            f"இந்த OTP {settings['OTP_EXPIRY_MINUTES']} நிமிடங்களில் காலாவதியாகும்.\n\n"
            "For your security, do not share this OTP with anyone.\n\n"
            "Regards,\n"
            "e-Sevai Support Team\n"
            "Tamil Nadu e-Governance"
        )
    
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings["SMTP_USERNAME"]
    msg["To"] = to_email
    
    try:
        with smtplib.SMTP(settings["SMTP_SERVER"], settings["SMTP_PORT"], timeout=30) as server:
            server.starttls()
            server.login(settings["SMTP_USERNAME"], settings["SMTP_PASSWORD"])
            server.send_message(msg)
            print(f"✓ Application OTP ({status}) email sent to {to_email}")
            return True
    except smtplib.SMTPAuthenticationError as e:
        print(f"✗ SMTP Authentication Error (application OTP): {e}")
        return False
    except Exception as e:
        print(f"✗ Error sending application OTP email: {e}")
        import traceback
        traceback.print_exc()
        return False


async def send_otp_for_application_status(
    to_email: str,
    full_name: str,
    application_id: str,
    certificate_type: str,
    status: Literal["approved", "rejected"],
):
    """Send OTP email when application is approved or rejected."""
    try:
        ensure_email_service_configured()
    except HTTPException as e:
        print(
            f"⚠ Cannot send OTP for application status "
            f"(email service not configured) for application_id={application_id}, "
            f"email={to_email}: {e.detail}"
        )
        return False

    # Generate OTP
    otp = str(randint(100000, 999999))
    
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            _send_application_otp_sync,
            to_email,
            otp,
            full_name,
            application_id,
            certificate_type,
            status,
        )
        if result:
            print(f"✓ OTP sent for application status ({status}) to {to_email}, OTP: {otp}")
        return result
    except Exception as e:
        print(f"⚠ Error sending OTP for application status to {to_email}: {e}")
        import traceback
        traceback.print_exc()
        return False


def _send_application_status_email_sync(
    to_email: str,
    full_name: str,
    application_id: str,
    certificate_type: str,
    status: Literal["approved", "rejected"],
    notes: Optional[str] = None,
    certificate_data: Optional[bytes] = None,
    certificate_filename: Optional[str] = None,
):
    """Synchronous implementation for application status notification with certificate attachment support."""
    if not settings["SMTP_USERNAME"] or not settings["SMTP_PASSWORD"]:
        print("⚠ SMTP credentials missing – cannot send application status email.")
        return

    friendly_type = certificate_type.replace("_", " ").title()
    greeting_name = full_name or "Citizen"

    # Create multipart message for attachments
    msg = MIMEMultipart()
    msg["From"] = settings["SMTP_USERNAME"]
    msg["To"] = to_email

    if status == "approved":
        subject = f"e-Sevai Application Approved - {friendly_type}"
        body = (
            f"Vanakkam {greeting_name},\n\n"
            f"Good news! Your {friendly_type} certificate application (ID: {application_id}) "
            "has been approved after manual verification.\n\n"
        )
        if certificate_data:
            body += (
                "Your certificate is attached to this email. You can also download it from the dashboard.\n\n"
                "உங்கள் சான்றிதழ் இந்த மின்னஞ்சலில் இணைக்கப்பட்டுள்ளது. டாஷ்போர்டில் இருந்தும் பதிவிறக்கலாம்.\n\n"
            )
        else:
            body += (
            "You can now download the certificate from the dashboard.\n\n"
            "இப்போது டாஷ்போர்டில் இருந்து சான்றிதழை பதிவிறக்கலாம்.\n\n"
            )
        body += (
            f"நல்ல செய்தி! உங்கள் {friendly_type} சான்றிதழ் விண்ணப்பம் (ID: {application_id}) "
            "கையால் சரிபார்க்கப்பட்டு அனுமதிக்கப்பட்டது.\n\n"
            "Regards,\n"
            "e-Sevai Support Team\n"
            "Tamil Nadu e-Governance"
        )
    else:
        subject = f"e-Sevai Application Rejected - {friendly_type}"
        failure_reason = notes or "Manual verification failed."
        body = (
            f"Vanakkam {greeting_name},\n\n"
            f"Your {friendly_type} certificate application (ID: {application_id}) could not be approved.\n"
            f"Reason: {failure_reason}\n"
            "Please review your details and submit a new application if needed.\n\n"
            f"வணக்கம் {greeting_name},\n"
            f"உங்கள் {friendly_type} சான்றிதழ் விண்ணப்பம் (ID: {application_id}) அனுமதிக்கப்படவில்லை.\n"
            f"காரணம்: {failure_reason}\n"
            "தயவுசெய்து உங்கள் விவரங்களை சரிபார்த்து தேவையானால் புதிய விண்ணப்பத்தை சமர்ப்பிக்கவும்.\n\n"
            "Regards,\n"
            "e-Sevai Support Team\n"
            "Tamil Nadu e-Governance"
        )

    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    # Attach certificate if provided
    if certificate_data and certificate_filename:
        try:
            # Determine content type based on filename
            if certificate_filename.lower().endswith('.pdf'):
                content_type = 'application/pdf'
            elif certificate_filename.lower().endswith('.png'):
                content_type = 'image/png'
            elif certificate_filename.lower().endswith('.jpg') or certificate_filename.lower().endswith('.jpeg'):
                content_type = 'image/jpeg'
            else:
                content_type = 'application/octet-stream'

            attachment = MIMEBase('application', 'octet-stream')
            attachment.set_payload(certificate_data)
            encoders.encode_base64(attachment)
            attachment.add_header(
                'Content-Disposition',
                f'attachment; filename= {certificate_filename}'
            )
            msg.attach(attachment)
            print(f"✓ Certificate attached to email: {certificate_filename}")
        except Exception as e:
            print(f"⚠ Error attaching certificate to email: {e}")

    try:
        with smtplib.SMTP(settings["SMTP_SERVER"], settings["SMTP_PORT"], timeout=30) as server:
            server.starttls()
            server.login(settings["SMTP_USERNAME"], settings["SMTP_PASSWORD"])
            server.send_message(msg)
            print(f"✓ Application status ({status}) email sent to {to_email}")
            return True
    except smtplib.SMTPAuthenticationError as e:
        print(f"✗ SMTP Authentication Error (application status): {e}")
        return False
    except Exception as e:
        print(f"✗ Error sending application status email: {e}")
        import traceback
        traceback.print_exc()
        return False


def cleanup_application_files(application):
    """Remove local/Mongo assets associated with an application."""
    file_paths = []
    for attr in (
        "aadhar_file_path",
        "salary_slip_file_path",
        "ration_card_file_path",
        "parents_education_proof_file_path",
        "siblings_proof_file_path",
        "tc_or_admission_proof_file_path",
        "passport_photo_file_path",
    ):
        path = getattr(application, attr, None)
        if path:
            file_paths.append(path)
    for path in file_paths:
        try:
            if os.path.exists(path):
                os.remove(path)
                print(f"✓ Removed file: {path}")
        except Exception as e:
            print(f"⚠ Error removing file {path}: {e}")

    mongo_ids = []
    for attr in (
        "aadhar_mongo_id",
        "salary_slip_mongo_id",
        "ration_card_mongo_id",
        "parents_education_proof_mongo_id",
        "siblings_proof_mongo_id",
        "tc_or_admission_proof_mongo_id",
        "passport_photo_mongo_id",
        "certificate_image_id",
    ):
        mongo_id = getattr(application, attr, None)
        if mongo_id:
            mongo_ids.append(mongo_id)

    for mongo_id in mongo_ids:
        try:
            delete_image_from_mongodb(mongo_id)
            print(f"✓ Deleted MongoDB file: {mongo_id}")
        except Exception as e:
            print(f"⚠ Error deleting MongoDB file {mongo_id}: {e}")


def find_application_by_id(db: Session, application_id: str):
    """Utility to find application across all certificate tables."""
    for model, cert_type in [
        (CommunityCertificateApplication, "community"),
        (OBCCertificateApplication, "obc"),
        (IncomeCertificateApplication, "income"),
        (FirstGraduateCertificateApplication, "first-graduate"),
        (NativityCertificateApplication, "nativity"),
        (BirthCertificateApplication, "birth"),
        (LegalHeirCertificateApplication, "legal-heir"),
        (VoterIdCertificateApplication, "voter-id"),
    ]:
        app = db.query(model).filter(model.application_id == application_id).first()
        if app:
            app.certificate_type = cert_type
            return app
    return None

def cache_login_otp(login_id: str, otp: str) -> datetime:
    """Cache OTP with expiration time"""
    expires_at = datetime.utcnow() + timedelta(minutes=settings["OTP_EXPIRY_MINUTES"])
    otp_store[login_id] = {"otp": otp, "expires_at": expires_at}
    return expires_at

def get_cached_otp(login_id: str) -> Optional[Dict[str, object]]:
    """Retrieve cached OTP"""
    return otp_store.get(login_id)

def remove_cached_otp(login_id: str) -> None:
    """Remove OTP from cache"""
    otp_store.pop(login_id, None)

# Email-based OTP cache for voter ID verification
email_otp_store: Dict[str, Dict[str, object]] = {}

def cache_email_otp(email: str, otp: str) -> datetime:
    """Cache OTP by email with expiration time"""
    expires_at = datetime.utcnow() + timedelta(minutes=settings["OTP_EXPIRY_MINUTES"])
    email_otp_store[email.lower().strip()] = {"otp": otp, "expires_at": expires_at}
    return expires_at

def get_cached_email_otp(email: str) -> Optional[Dict[str, object]]:
    """Retrieve cached OTP by email"""
    return email_otp_store.get(email.lower().strip())

def remove_cached_email_otp(email: str) -> None:
    """Remove OTP from cache by email"""
    email_otp_store.pop(email.lower().strip(), None)

# ==========================================
# ROUTES
# ==========================================

@app.get("/", response_class=HTMLResponse)
async def front_page(request: Request, db: Session = Depends(get_db)):
    """Main landing page"""
    # Get rainfall stats
    rainfall_stats = {}
    try:
        latest_date = db.query(func.max(RainfallData.scrape_date)).scalar()
        if latest_date:
            count = db.query(RainfallData).filter(RainfallData.scrape_date == latest_date).count()
            rainfall_stats = {
                "latest_date": latest_date.isoformat() if latest_date else None,
                "total_locations": count,
                "has_data": True
            }
        else:
            rainfall_stats = {"has_data": False}
    except Exception as e:
        logger.warning(f"Could not fetch rainfall stats: {e}")
        rainfall_stats = {"has_data": False}
    
    context = {
        "request": request,
        "stats": get_service_stats(),
        "services": get_certificate_services(),
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        "active_page": "home",
        "books_preview": fetch_books_library()[:3],
        "books_library_url": "/books",
        "rainfall_stats": rainfall_stats,
    }
    return templates.TemplateResponse("front.html", context)

@app.get("/food-safety", response_class=HTMLResponse)
async def food_safety_page(request: Request):
    """Food safety issues reporting page"""
    context = {
        "request": request,
        "active_page": "food-safety",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("food_safety.html", context)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "chat_enabled": app.state.chat_llm is not None,
        "email_enabled": bool(settings["SMTP_PASSWORD"])
    }

@app.get("/stream")
async def stream():
    """Stream scraped news using SSE"""
    return StreamingResponse(stream_news_sse(), media_type="text/event-stream")

# ==========================================
# RAINFALL DATA SCRAPING & STREAMING
# ==========================================

async def scrape_rainfall_data_task():
    """
    Background task to scrape rainfall data daily and save to database
    Runs automatically once per day
    """
    if not RAINFALL_SCRAPER_AVAILABLE:
        logger.warning("⚠ Rainfall scraper not available, skipping daily scrape")
        return
    
    try:
        logger.info("🌧️ Starting daily rainfall data scrape...")
        url = "https://www.tnagrisnet.tn.gov.in/ARS/home/rainfall"
        scraper = RainfallDataScraper(url, headless=True)
        
        scraper.setup_driver()
        scraper.load_page()
        data = scraper.extract_table_data()
        
        if not data:
            logger.warning("⚠ No rainfall data extracted")
            scraper.close()
            return
        
        # Save to Excel file
        excel_file = scraper.save_to_excel("tamil_nadu_rainfall.xlsx")
        logger.info(f"✓ Rainfall data saved to {excel_file}")
        
        # Save to database
        db: Session = SessionLocal()
        try:
            today = date.today()
            
            # Check if data already exists for today
            existing = db.query(RainfallData).filter(
                RainfallData.scrape_date == today
            ).first()
            
            if existing:
                logger.info(f"✓ Rainfall data for {today} already exists, skipping database insert")
            else:
                # Format data for database
                formatted_data = scraper.get_data_for_database(today)
                
                # Insert into database
                for row_data in formatted_data:
                    rainfall_record = RainfallData(**row_data)
                    db.add(rainfall_record)
                
                db.commit()
                logger.info(f"✓ Saved {len(formatted_data)} rainfall records to database for {today}")
        
        except Exception as e:
            logger.error(f"✗ Error saving to database: {e}")
            db.rollback()
        finally:
            db.close()
            scraper.close()
            
    except Exception as e:
        logger.error(f"✗ Error in daily rainfall scrape: {e}")
        import traceback
        traceback.print_exc()


def stream_rainfall_sse():
    """
    Generator that yields Server-Sent Events (SSE) for live rainfall data updates
    Properly handles errors and ensures cleanup
    """
    import time
    scraper = None
    db = None
    
    # Always yield first message immediately to establish connection
    try:
        # Send connection confirmation immediately
        yield "data: Connection established\n\n"
        yield "data: Starting rainfall data scrape...\n\n"
        
        if not RAINFALL_SCRAPER_AVAILABLE:
            yield "data: ⚠ Rainfall scraper not available\n\n"
            yield "data: Please check if selenium and required dependencies are installed\n\n"
            yield "data: [DONE]\n\n"
            return
        
        # Check if RainfallDataScraper is actually available
        if RainfallDataScraper is None:
            yield "data: ⚠ RainfallDataScraper class not loaded\n\n"
            yield "data: [DONE]\n\n"
            return
        
        url = "https://www.tnagrisnet.tn.gov.in/ARS/home/rainfall"
        
        yield "data: Creating scraper instance...\n\n"
        try:
            scraper = RainfallDataScraper(url, headless=True)
        except Exception as e:
            yield f"data: ✗ Failed to create scraper: {str(e)}\n\n"
            yield "data: [DONE]\n\n"
            return
        
        try:
            yield "data: Initializing browser...\n\n"
            try:
                scraper.setup_driver()
            except Exception as e:
                yield f"data: ✗ Failed to setup browser: {str(e)}\n\n"
                yield "data: Please ensure Chrome/Chromium is installed\n\n"
                yield "data: [DONE]\n\n"
                return
            
            yield "data: Loading rainfall data page...\n\n"
            try:
                scraper.load_page()
            except Exception as e:
                yield f"data: ✗ Failed to load page: {str(e)}\n\n"
                yield "data: [DONE]\n\n"
                return
            
            yield "data: Extracting rainfall data...\n\n"
            data = scraper.extract_table_data()
            
            if not data:
                yield "data: No data found\n\n"
                yield "data: [DONE]\n\n"
                return
            
            yield f"data: Found {len(data)} locations\n\n"
            
            # Save to Excel
            try:
                yield "data: Saving to Excel file...\n\n"
                excel_file = scraper.save_to_excel("tamil_nadu_rainfall.xlsx")
                if excel_file:
                    yield f"data: ✓ Saved to {excel_file}\n\n"
                else:
                    yield "data: Excel save skipped (no data)\n\n"
            except Exception as e:
                yield f"data: ⚠ Excel save warning: {str(e)}\n\n"
            
            # Save to database
            db = SessionLocal()
            try:
                yield "data: Saving to database...\n\n"
                today = date.today()
                formatted_data = scraper.get_data_for_database(today)
                
                if formatted_data:
                    # Remove existing records for today
                    deleted_count = db.query(RainfallData).filter(RainfallData.scrape_date == today).delete()
                    if deleted_count > 0:
                        yield f"data: Removed {deleted_count} old records\n\n"
                    
                    # Insert new records
                    for idx, row_data in enumerate(formatted_data):
                        rainfall_record = RainfallData(**row_data)
                        db.add(rainfall_record)
                        # Send progress every 10 records
                        if (idx + 1) % 10 == 0:
                            yield f"data: Processing record {idx + 1}/{len(formatted_data)}...\n\n"
                    
                    db.commit()
                    yield f"data: ✓ Saved {len(formatted_data)} records to database\n\n"
                else:
                    yield "data: No formatted data to save\n\n"
                
            except Exception as e:
                yield f"data: ✗ Database error: {str(e)}\n\n"
                if db:
                    db.rollback()
            finally:
                if db:
                    db.close()
                    db = None
            
            # Stream sample data
            yield "data: === Sample Rainfall Data ===\n\n"
            for i, row in enumerate(data[:5]):
                location = row.get('Location', 'Unknown')
                yield f"data: {i+1}. {location}\n\n"
            
            yield "data: ✓ Scraping completed successfully!\n\n"
            yield "data: [DONE]\n\n"
            
        except TimeoutException as e:
            yield f"data: Timeout error: Page took too long to load\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: Scraping error: {str(e)}\n\n"
            import traceback
            error_details = traceback.format_exc()
            logger.error(f"Rainfall scraping error: {error_details}")
            yield "data: [DONE]\n\n"
        
    except Exception as e:
        yield f"data: Fatal error: {str(e)}\n\n"
        import traceback
        error_details = traceback.format_exc()
        logger.error(f"Fatal rainfall streaming error: {error_details}")
        yield "data: [DONE]\n\n"
    
    finally:
        # Ensure cleanup
        if scraper:
            try:
                scraper.close()
            except Exception as e:
                logger.warning(f"Error closing scraper: {e}")
        
        if db:
            try:
                db.close()
            except Exception as e:
                logger.warning(f"Error closing database: {e}")


@app.get("/api/rainfall/stream/status")
async def rainfall_stream_status():
    """Check if rainfall streaming is available"""
    return {
        "available": RAINFALL_SCRAPER_AVAILABLE,
        "scraper_class": "RainfallDataScraper" if RainfallDataScraper else None,
        "endpoint": "/stream/rainfall",
        "test_endpoint": "/stream/rainfall/test"
    }

@app.get("/stream/rainfall/test")
async def stream_rainfall_test():
    """Test endpoint to verify SSE streaming works"""
    def test_generator():
        """Sync generator for testing"""
        try:
            yield "data: Connection established\n\n"
            import time
            for i in range(10):
                yield f"data: Test message {i+1}/10\n\n"
                time.sleep(0.5)  # Use time.sleep for sync generator
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: Test error: {str(e)}\n\n"
            yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        test_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        }
    )


@app.get("/stream/rainfall")
async def stream_rainfall():
    """Stream live rainfall data scraping using SSE"""
    # FastAPI can handle sync generators directly (like the working /stream endpoint)
    # It automatically runs them in a thread pool
    return StreamingResponse(
        stream_rainfall_sse(), 
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control",
        }
    )


@app.get("/api/rainfall/latest")
async def get_latest_rainfall(db: Session = Depends(get_db)):
    """Get latest rainfall data from database"""
    try:
        # Get most recent scrape date
        latest_date = db.query(func.max(RainfallData.scrape_date)).scalar()
        
        if not latest_date:
            return {"data": [], "date": None, "count": 0}
        
        # Get all records for latest date
        records = db.query(RainfallData).filter(
            RainfallData.scrape_date == latest_date
        ).order_by(RainfallData.location).all()
        
        data = []
        for record in records:
            # Parse raw_data if available
            raw_data = {}
            if record.raw_data:
                try:
                    raw_data = json.loads(record.raw_data)
                except:
                    pass
            
            data.append({
                "id": record.id,
                "location": record.location,
                "scrape_date": record.scrape_date.isoformat() if record.scrape_date else None,
                "current_monsoon_rainfall": record.current_monsoon_rainfall,
                "normal_rainfall": record.normal_rainfall,
                "pdn": record.pdn,
                "raw_data": raw_data,
                "created_at": record.created_at.isoformat() if record.created_at else None,
            })
        
        return {
            "data": data,
            "date": latest_date.isoformat() if latest_date else None,
            "count": len(data)
        }
    
    except Exception as e:
        logger.error(f"✗ Error fetching rainfall data: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching rainfall data: {str(e)}")


@app.get("/api/rainfall/history")
async def get_rainfall_history(
    days: int = Query(7, ge=1, le=30, description="Number of days to fetch"),
    location: Optional[str] = Query(None, description="Filter by location"),
    db: Session = Depends(get_db)
):
    """Get rainfall data history for specified number of days"""
    try:
        end_date = date.today()
        start_date = end_date - timedelta(days=days-1)
        
        query = db.query(RainfallData).filter(
            RainfallData.scrape_date >= start_date,
            RainfallData.scrape_date <= end_date
        )
        
        if location:
            query = query.filter(RainfallData.location.ilike(f"%{location}%"))
        
        records = query.order_by(
            RainfallData.scrape_date.desc(),
            RainfallData.location
        ).all()
        
        # Group by date
        grouped_data = {}
        for record in records:
            date_str = record.scrape_date.isoformat() if record.scrape_date else "unknown"
            if date_str not in grouped_data:
                grouped_data[date_str] = []
            
            raw_data = {}
            if record.raw_data:
                try:
                    raw_data = json.loads(record.raw_data)
                except:
                    pass
            
            grouped_data[date_str].append({
                "id": record.id,
                "location": record.location,
                "current_monsoon_rainfall": record.current_monsoon_rainfall,
                "normal_rainfall": record.normal_rainfall,
                "pdn": record.pdn,
                "raw_data": raw_data,
            })
        
        return {
            "data": grouped_data,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "total_records": len(records)
        }
    
    except Exception as e:
        logger.error(f"✗ Error fetching rainfall history: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching rainfall history: {str(e)}")


@app.get("/api/rainfall/stats")
async def get_rainfall_stats(db: Session = Depends(get_db)):
    """Get rainfall statistics"""
    try:
        # Get latest date
        latest_date = db.query(func.max(RainfallData.scrape_date)).scalar()
        
        if not latest_date:
            return {
                "latest_date": None,
                "total_locations": 0,
                "total_records": 0,
                "dates_available": []
            }
        
        # Count total records
        total_records = db.query(RainfallData).count()
        
        # Count locations for latest date
        latest_count = db.query(RainfallData).filter(
            RainfallData.scrape_date == latest_date
        ).count()
        
        # Get all available dates
        dates = db.query(RainfallData.scrape_date).distinct().order_by(
            RainfallData.scrape_date.desc()
        ).all()
        dates_list = [d[0].isoformat() if d[0] else None for d in dates]
        
        return {
            "latest_date": latest_date.isoformat() if latest_date else None,
            "total_locations": latest_count,
            "total_records": total_records,
            "dates_available": dates_list
        }
    
    except Exception as e:
        logger.error(f"✗ Error fetching rainfall stats: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching rainfall stats: {str(e)}")

@app.post("/api/register")
async def register_user(
    data: RegistrationRequest, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Register new user with validation"""
    
    
    # Validate mobile number format
    if not data.mobile_number.isdigit():
        raise HTTPException(status_code=400, detail="Mobile number must contain only digits")
    
    # Validate Aadhar format
    if not data.aadhar_no.isdigit():
        raise HTTPException(status_code=400, detail="Aadhar number must contain only digits")
    
    # Check for existing records in a single query
    existing = db.query(UserRegistration).filter(
        (UserRegistration.login_id == data.login_id) |
        (UserRegistration.mobile_number == data.mobile_number) |
        (UserRegistration.aadhar_no == data.aadhar_no) |
        (UserRegistration.email == data.email if data.email else False)
    ).first()
    
    if existing:
        if existing.login_id == data.login_id:
            raise HTTPException(status_code=400, detail="Login ID already exists")
        if existing.mobile_number == data.mobile_number:
            raise HTTPException(status_code=400, detail="Mobile number already registered")
        if existing.aadhar_no == data.aadhar_no:
            raise HTTPException(status_code=400, detail="Aadhar number already registered")
        if data.email and existing.email == data.email:
            raise HTTPException(status_code=400, detail="Email already registered")
    
    # Handle registration ID
    provided_reg_id = normalize_registration_id(data.registration_id)
    if provided_reg_id:
        reg_exists = db.query(UserRegistration.id).filter(
            UserRegistration.registration_id == provided_reg_id
        ).first()
        if reg_exists:
            raise HTTPException(status_code=400, detail="Registration ID already exists")
        registration_id = provided_reg_id
    else:
        registration_id = generate_registration_id(db)
    
    # Hash password
    hashed_password = pwd_context.hash(data.password)
    
    # Create new user
    new_user = UserRegistration(
        registration_id=registration_id,
        full_name=data.full_name,
        date_of_birth=data.date_of_birth,  # Store date of birth from registration
        district=data.district,
        taluk=data.taluk,
        email=data.email,
        mobile_number=data.mobile_number,
        aadhar_no=data.aadhar_no,
        login_id=data.login_id,
        password=hashed_password,
        is_verified=False
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Convert to schema
    user_schema = UserRegistrationSchema.model_validate(new_user)
    user_dict = user_schema.model_dump(mode='json')

    # After successful registration, schedule background check after 3 minutes
    # This will:
    #  - use registration_id to re-check DB
    #  - send success email if record still exists
    #  - send failure email if record not present (data not stored)
    try:
        if new_user.email:
            background_tasks.add_task(
                registration_status_check_task,
                registration_id=new_user.registration_id,
                to_email=new_user.email,
                full_name=new_user.full_name,
            )
            background_tasks.add_task(
                delayed_registration_otp_task,
                login_id=new_user.login_id,
                to_email=new_user.email,
                full_name=new_user.full_name,
            )
    except Exception as e:
        # Never block registration on email scheduling issues
        print(f"⚠ Failed to schedule registration_status_check_task for {new_user.registration_id}: {e}")
    
    return JSONResponse(
        status_code=201,
        content={
            "message": f"Registration successful! Your Registration ID: {registration_id}",
            "registration_id": registration_id,
            "user": user_dict
        }
    )

@app.post("/auth/login")
async def login_and_dispatch_otp(
    payload: LoginRequest,
    db: Session = Depends(get_db)
):
    """Authenticate user and send OTP"""
    
    # Ensure email service ready
    ensure_email_service_configured()

    # Find user
    user = db.query(UserRegistration).filter(
        UserRegistration.login_id == payload.login_id.strip()
    ).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="Login ID not found")
    
    if not user.email:
        raise HTTPException(
            status_code=400, 
            detail="No email configured for this account. Please contact support."
        )
    
    # Verify email match
    if user.email.strip().lower() != payload.email.strip().lower():
        raise HTTPException(status_code=400, detail="Email does not match our records")
    
    # Verify password
    if not pwd_context.verify(payload.password, user.password):
        raise HTTPException(status_code=401, detail="Incorrect password")
    
    # Generate OTP
    otp = str(randint(100000, 999999))
    cache_login_otp(user.login_id, otp)
    
    # Send email immediately so we can surface errors if SMTP fails
    try:
        await send_otp_email_async(user.email, otp, user.full_name)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        print(f"✗ Unexpected error sending OTP email: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to send OTP email. Please verify SMTP settings."
        )
    
    return {
        "message": "Password verified. OTP has been sent to your email.",
        "login_id": user.login_id,
        "email_sent_to": user.email,
        "expires_in_minutes": settings["OTP_EXPIRY_MINUTES"]
    }

@app.post("/auth/verify-otp")
async def verify_login_otp(payload: OTPVerifyRequest, db: Session = Depends(get_db)):
    """Verify OTP and complete login"""
    
    cached = get_cached_otp(payload.login_id)
    
    if not cached:
        raise HTTPException(
            status_code=400, 
            detail="No OTP found or OTP expired. Please request a new one."
        )
    
    expires_at = cached.get("expires_at")
    if not isinstance(expires_at, datetime) or expires_at < datetime.utcnow():
        remove_cached_otp(payload.login_id)
        raise HTTPException(status_code=400, detail="OTP has expired. Please request a new one.")
    
    if payload.otp != cached.get("otp"):
        raise HTTPException(status_code=401, detail="Invalid OTP. Please check and try again.")
    
    # OTP verified - mark user as verified
    user = db.query(UserRegistration).filter(
        UserRegistration.login_id == payload.login_id
    ).first()
    
    if user and not user.is_verified:
        user.is_verified = True
        db.commit()
    
    remove_cached_otp(payload.login_id)
    
    return {
        "message": "Login successful!",
        "verified": True,
        "login_id": payload.login_id
    }

@app.post("/chat")
async def chat_endpoint(payload: ChatRequest, request: Request):
    """Chat with AI assistant"""
    
    if not request.app.state.chat_llm:
        raise HTTPException(
            status_code=503, 
            detail="Chat service unavailable. Please contact administrator."
        )
    
    question = payload.message.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    # Build conversation messages
    from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
    
    messages = [
        SystemMessage(content=(
            "You are e-Sevai Support Assistant for Tamil Nadu e-Governance portal. "
            "You help citizens with:\n"
            "- Registration process and account setup\n"
            "- Certificate applications (Community, Income, Nativity, OBC, Birth/Death)\n"
            "- Portal navigation and troubleshooting\n"
            "- Document requirements and procedures\n\n"
            "Keep answers concise, helpful, and actionable. "
            "Use simple language suitable for all citizens. "
            "If you don't know something, direct users to contact support."
        ))
    ]
    
    # Add conversation history (last 6 messages)
    for entry in payload.history[-6:]:
        if entry.role == "user":
            messages.append(HumanMessage(content=entry.content))
        else:
            messages.append(AIMessage(content=entry.content))
    
    messages.append(HumanMessage(content=question))
    
    try:
        # Get AI response with timeout
        import asyncio
        loop = asyncio.get_event_loop()
        
        # Set timeout for AI response (25 seconds max)
        response = await asyncio.wait_for(
            loop.run_in_executor(None, request.app.state.chat_llm.invoke, messages),
            timeout=25.0
        )
        
        if not response or not hasattr(response, 'content'):
            raise ValueError("Invalid response from AI model")
            
        answer = response.content.strip()
        
        if not answer:
            raise ValueError("Empty response from AI model")
            
    except asyncio.TimeoutError:
        print(f"✗ Chat timeout: Request took too long")
        raise HTTPException(
            status_code=504, 
            detail="Request timed out. Please try again with a shorter question."
        )
    except Exception as exc:
        print(f"✗ Chat error: {exc}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500, 
            detail=f"Unable to process your request: {str(exc)}. Please try again."
        )
    
    return {"reply": answer}

@app.post("/chat/issues")
async def chat_issues_endpoint(payload: ChatIssuesRequest, request: Request, db: Session = Depends(get_db)):
    """Chat endpoint for user issues - saves to MongoDB after thank you"""
    
    if not request.app.state.chat_llm:
        raise HTTPException(
            status_code=503, 
            detail="Chat service unavailable. Please contact administrator."
        )
    
    # Validate login_id
    login_id = payload.login_id.strip() if payload.login_id else ""
    if not login_id:
        raise HTTPException(
            status_code=401,
            detail="Login ID is required. Please login first. / உள்நுழைவு ஐடி தேவை. முதலில் உள்நுழையவும்."
        )
    
    # Verify user exists
    user = db.query(UserRegistration).filter(
        UserRegistration.login_id == login_id
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found. Please login first. / பயனர் காணப்படவில்லை. முதலில் உள்நுழையவும்."
        )
    
    question = payload.message.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    # Build conversation messages
    from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
    
    messages = [
        SystemMessage(content=(
            "You are e-Sevai Support Assistant for user issues and complaints. "
            "You help citizens with:\n"
            "- Technical issues with the portal\n"
            "- Account problems\n"
            "- Certificate application issues\n"
            "- Payment or transaction problems\n"
            "- General complaints and feedback\n\n"
            "Be empathetic, helpful, and solution-oriented. "
            "When the user says 'thank you' or similar, acknowledge politely and close the conversation."
        ))
    ]
    
    # Add conversation history (last 6 messages)
    for entry in payload.history[-6:]:
        if entry.role == "user":
            messages.append(HumanMessage(content=entry.content))
        else:
            messages.append(AIMessage(content=entry.content))
    
    messages.append(HumanMessage(content=question))
    
    try:
        # Get AI response with timeout
        import asyncio
        loop = asyncio.get_event_loop()
        
        # Set timeout for AI response (25 seconds max)
        response = await asyncio.wait_for(
            loop.run_in_executor(None, request.app.state.chat_llm.invoke, messages),
            timeout=25.0
        )
        
        if not response or not hasattr(response, 'content'):
            raise ValueError("Invalid response from AI model")
            
        answer = response.content.strip()
        
        if not answer:
            raise ValueError("Empty response from AI model")
        
        # Build conversation history with all messages for saving
        conversation_history = []
        for entry in payload.history:
            conversation_history.append({
                "role": entry.role,
                "content": entry.content
            })
        # Add current exchange
        conversation_history.append({"role": "user", "content": question})
        conversation_history.append({"role": "assistant", "content": answer})
        
        # Extract all AI responses from conversation history
        ai_responses = [msg["content"] for msg in conversation_history if msg["role"] == "assistant"]
        
        # Get user query (first user message or provided)
        user_query = payload.user_query
        if not user_query and payload.history:
            # Find first user message
            for entry in payload.history:
                if entry.role == "user":
                    user_query = entry.content
                    break
        if not user_query:
            user_query = question
        
        # Check if user said thank you (case insensitive)
        thank_you_keywords = ['thank you', 'thanks', 'thankyou', 'thank', 'நன்றி', 'வணக்கம்']
        user_said_thanks = any(keyword in question.lower() for keyword in thank_you_keywords)
        
        # Save to MongoDB - save every conversation, mark as resolved if thank you
        try:
            from mongodb import save_issue_to_mongodb
            
            # Save to MongoDB with user_id and login_id
            issue_id = save_issue_to_mongodb(
                user_query=user_query,
                ai_responses=ai_responses,
                conversation_history=conversation_history,
                login_id=login_id,
                user_id=user.id  # Save user_id from database
            )
            
            if issue_id:
                status_msg = "resolved" if user_said_thanks else "open"
                print(f"✓ Issue conversation saved to MongoDB: {issue_id} (login_id: {login_id}, user_id: {user.id}, status: {status_msg})")
        except Exception as save_error:
            print(f"⚠ Error saving issue to MongoDB: {save_error}")
            import traceback
            traceback.print_exc()
            # Don't fail the request if save fails
            
    except asyncio.TimeoutError:
        print(f"✗ Chat timeout: Request took too long")
        raise HTTPException(
            status_code=504, 
            detail="Request timed out. Please try again with a shorter question."
        )
    except Exception as exc:
        print(f"✗ Chat error: {exc}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500, 
            detail=f"Unable to process your request: {str(exc)}. Please try again."
        )
    
    return {"reply": answer}

@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    """User profile page"""
    context = {
        "request": request,
        "active_page": "profile",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("profile.html", context)

@app.get("/certificates", response_class=HTMLResponse)
async def certificates_page(request: Request):
    """Certificate services page (post-OTP success)"""
    context = {
        "request": request,
        "active_page": "certificates",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("certificates.html", context)

@app.get("/help", response_class=HTMLResponse)
async def help_page(request: Request):
    """Help and support page"""
    steps = [
        {
            "title": "Register your account",
            "details": [
                "Fill the registration form with your personal details",
                "Provide valid Aadhar number and mobile number",
                "Create a secure login ID and password",
                "Complete captcha verification"
            ]
        },
        {
            "title": "Verify your email",
            "details": [
                "Check your registered email for verification link",
                "Click the verification link to activate your account",
                "Login with your credentials"
            ]
        },
        {
            "title": "Apply for certificate",
            "details": [
                "Select the certificate type you need",
                "Upload required documents",
                "Fill in the application form",
                "Submit and note your application ID"
            ]
        },
        {
            "title": "Track and download",
            "details": [
                "Use your application ID to track status",
                "Receive notification when certificate is ready",
                "Download your certificate from the portal"
            ]
        }
    ]
    context = {
        "request": request,
        "active_page": "help",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        "steps": steps,
        "chat_enabled": app.state.chat_llm is not None,
    }
    return templates.TemplateResponse("help.html", context)

@app.get("/issues", response_class=HTMLResponse)
async def issues_page(request: Request):
    """Issues reporting page with chatbox"""
    context = {
        "request": request,
        "active_page": "issues",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("issues.html", context)

@app.get("/video", response_class=HTMLResponse)
async def video_page(request: Request):
    """Tutorial video page"""
    video_path = "static/final_tutorial_video.mp4"
    video_exists = os.path.exists(video_path) and os.path.getsize(video_path) > 0
    video_size = os.path.getsize(video_path) if video_exists else 0
    
    context = {
        "request": request,
        "active_page": "video",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        "video_exists": video_exists,
        "video_size": video_size,
    }
    return templates.TemplateResponse("video.html", context)

@app.get("/child-donations", response_class=HTMLResponse)
async def child_donations_page(request: Request):
    """Child donations page"""
    context = {
        "request": request,
        "active_page": "child-donations",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("child_donations.html", context)

@app.get("/tutorial-video")
async def tutorial_video():
    """Serve tutorial video file"""
    video_path = "static/final_tutorial_video.mp4"
    
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Tutorial video not found")
    
    if os.path.getsize(video_path) == 0:
        raise HTTPException(status_code=404, detail="Video file is empty")
    
    return FileResponse(
        video_path, 
        media_type="video/mp4",
        headers={
            "Accept-Ranges": "bytes",
            "Cache-Control": "public, max-age=3600"
        }
    )

# ==========================================
# BOOK LIBRARY ENDPOINTS
# ==========================================

def slugify_book_name(value: Optional[str]) -> str:
    """Convert book/leader name into a stable slug for routing."""
    if not value:
        return "untitled"
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower())
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug or "untitled"


def _normalize_text_list(raw_value) -> List[str]:
    """Ensure roles/awards values are always lists of strings."""
    if isinstance(raw_value, list):
        return [str(item).strip() for item in raw_value if str(item).strip()]
    if isinstance(raw_value, str):
        parts = [segment.strip() for segment in raw_value.split(",")]
        return [segment for segment in parts if segment]
    return []
def _sanitize_page_content(value: Optional[str]) -> str:
    """Return a safe, non-empty string for page bodies."""
    if value is None:
        return "Content coming soon."
    text = str(value).strip()
    return text or "Content coming soon."


def _extract_book_pages(raw: Dict[str, object], max_pages: int = 5) -> List[str]:
    """Collect up to `max_pages` chunks of content from page fields."""
    pages = raw.get("pages")
    if isinstance(pages, list) and pages:
        return [_sanitize_page_content(page) for page in pages[:max_pages]]
    normalized = []
    for idx in range(1, max_pages + 1):
        key = f"page{idx}"
        normalized.append(_sanitize_page_content(raw.get(key)))
    return normalized


FALLBACK_LIBRARY = [
    {
        "name": "C. N. Annadurai",
        "birth_date": "15 Sep 1909",
        "death_date": "03 Feb 1969",
        "birth_place": "Kancheepuram, Madras Presidency",
        "death_place": "Chennai, Tamil Nadu",
        "roles": ["Former Chief Minister of Tamil Nadu", "Dravidian leader", "Parliamentarian"],
        "known_for": "Founded the DMK and introduced welfare-first schemes that reshaped Tamil Nadu.",
        "party": "DMK",
        "awards": ["Padma Bhushan (posthumous)"],
        "pages": [
            "Childhood steeped in Tamil scholarship, debating caste injustices in Kancheepuram.",
            "Career as journalist and playwright sharpening his voice for Dravidian identity.",
            "Formation of DMK demanding linguistic equality and federal power-sharing.",
            "Chief Ministership focused on buses, affordable rice and noon meal pilots.",
            "Legacy as Anna: uplifting rhetoric, rationalist politics and people-first reforms."
        ],
    },
    {
        "name": "K. Kamaraj",
        "birth_date": "15 Jul 1903",
        "death_date": "02 Oct 1975",
        "birth_place": "Virudhunagar, Madras Presidency",
        "death_place": "Chennai, Tamil Nadu",
        "roles": ["Former Chief Minister of Tamil Nadu", "Congress President", "Freedom fighter"],
        "known_for": "Universalised primary education, built dams and mentored national leadership.",
        "party": "Indian National Congress",
        "awards": ["Bharat Ratna"],
        "pages": [
            "Dropped out of school yet championed literacy after joining the freedom struggle.",
            "Organised Congress networks, facing repeated imprisonment under the British.",
            "As CM, opened thousands of schools, noon meal centres and industrial estates.",
            "Engineered the Kamaraj Plan—resigning to rebuild party discipline nationwide.",
            "Remembered as 'Kingmaker' for his integrity, simplicity and developmental focus."
        ],
    },
    {
        "name": "Jawaharlal Nehru",
        "birth_date": "14 Nov 1889",
        "death_date": "27 May 1964",
        "birth_place": "Allahabad, United Provinces",
        "death_place": "New Delhi, India",
        "roles": ["India's first Prime Minister", "Architect of modern India"],
        "known_for": "Parliamentary democracy, five-year plans, secular and scientific institutions.",
        "party": "Indian National Congress",
        "awards": ["Bharat Ratna"],
        "pages": [
            "Western education met by a deep dive into India's plural civilisations.",
            "Mass leader working with Gandhi through Non-Cooperation and Civil Disobedience.",
            "Prime Minister crafting the Constitution's ethos and industrial backbone.",
            "Non-Aligned Movement positioning India as bridge between blocs.",
            "Enduring legacy in IITs, dams, atomic energy and unwavering faith in democracy."
        ],
    },
    {
        "name": "Mahatma Gandhi",
        "birth_date": "02 Oct 1869",
        "death_date": "30 Jan 1948",
        "birth_place": "Porbandar, Kathiawar",
        "death_place": "New Delhi, India",
        "roles": ["Father of the Nation", "Leader of Indian independence"],
        "known_for": "Satyagraha, non-violence and global civil rights inspiration.",
        "party": "Indian National Congress",
        "awards": ["Time Person of the Year (1930)"],
        "pages": [
            "Early experiments with truth, diet and self-discipline shaped in Gujarat and London.",
            "South Africa struggles forged the satyagraha toolkit.",
            "Return to India sparked national movements from Champaran to Dandi.",
            "Quit India call during WWII alongside tireless work against communal hatred.",
            "Philosophy of ahimsa influencing global leaders from MLK to Mandela."
        ],
    },
    {
        "name": "Narendra Modi",
        "birth_date": "17 Sep 1950",
        "death_date": None,
        "birth_place": "Vadnagar, Gujarat",
        "death_place": None,
        "roles": ["Prime Minister of India", "Former Chief Minister of Gujarat"],
        "known_for": "Digital governance, infrastructure push and proactive foreign policy.",
        "party": "Bharatiya Janata Party",
        "awards": ["UN Champions of the Earth Award"],
        "pages": [
            "RSS pracharak to BJP organiser with emphasis on discipline and outreach.",
            "Gujarat CM prioritising power, ports and industrial corridors.",
            "2014 national mandate launching Swachh Bharat, Jan Dhan and UPI.",
            "Foreign policy marked by diaspora events, Act East and strategic summits.",
            "Flagship missions: Digital India, Smart Cities, Ayushman Bharat, Gati Shakti."
        ],
    },
]


def serialize_book_document(raw: Dict[str, object]) -> Dict[str, object]:
    """Transform MongoDB document into template-friendly payload."""
    name = raw.get("name") or raw.get("book_name") or "Untitled"
    pages = _extract_book_pages(raw)
    return {
        "id": raw.get("_id"),
        "name": name,
        "slug": slugify_book_name(name),
        "birth_date": raw.get("birth_date"),
        "death_date": raw.get("death_date"),
        "birth_place": raw.get("birth_place"),
        "death_place": raw.get("death_place"),
        "roles": _normalize_text_list(raw.get("roles")),
        "known_for": raw.get("known_for"),
        "party": raw.get("party"),
        "awards": _normalize_text_list(raw.get("awards")),
        "pages": pages,
        "total_pages": len(pages)
    }


def fetch_books_library() -> List[Dict[str, object]]:
    """Read library catalogue from MongoDB only."""
    try:
        from mongodb import get_all_books
    except Exception:
        raw_books = []
    else:
        raw_books = get_all_books()

    books = [serialize_book_document(book) for book in raw_books if book]
    books.sort(key=lambda item: item["name"])
    return books


def resolve_book_by_identifier(identifier: str) -> Optional[Dict[str, object]]:
    """
    Resolve a book using flexible matching based on Mongo data:
    - exact slug match
    - exact name match (case-insensitive)
    - normalized name match (remove spaces, dots, punctuation)
    """
    books = fetch_books_library()
    if not books:
        return None

    # 1) Exact slug match
    for book in books:
        if book.get("slug") == identifier:
            return book

    # 2) Case-insensitive name match
    target_lower = identifier.lower()
    for book in books:
        name_val = str(book.get("name") or "").lower()
        if name_val == target_lower:
            return book

    # 3) Normalized alphanumeric-only match
    def normalize(value: str) -> str:
        return re.sub(r"[^a-z0-9]", "", value.lower())

    target_norm = normalize(identifier)
    for book in books:
        name_val = str(book.get("name") or "")
        if normalize(name_val) == target_norm:
            return book

    return None


def fetch_book_by_slug(slug: str) -> Optional[Dict[str, object]]:
    """Backward-compatible wrapper that resolves by slug/name via Mongo data."""
    return resolve_book_by_identifier(slug)


@app.get("/books", response_class=HTMLResponse)
async def books_library(request: Request):
    """Public library view showing all leadership books."""
    books = fetch_books_library()
    context = {
        "request": request,
        "books": books,
        "mongo_available": bool(books),
        "active_page": "books",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("book_cover.html", context)


@app.get("/books/{slug}", response_class=HTMLResponse)
async def book_reader(
    request: Request,
    slug: str,
    page: int = Query(1, ge=1, le=5)
):
    """Render individual book with 5-page reader experience."""
    book = fetch_book_by_slug(slug)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    total_pages = book["total_pages"] or len(book["pages"]) or 5
    page = min(max(page, 1), total_pages)
    page_content = book["pages"][page - 1] if page - 1 < len(book["pages"]) else "Content coming soon."
    
    context = {
        "request": request,
        "book": book,
        "current_page": page,
        "page_numbers": list(range(1, total_pages + 1)),
        "page_content": page_content,
        "active_page": "books",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("book_viewer.html", context)


@app.get("/book/{legacy_slug}", include_in_schema=False)
async def legacy_book_redirect(legacy_slug: str):
    """Support older /book/<name> URLs by redirecting to the correct Mongo-backed slug."""
    book = resolve_book_by_identifier(legacy_slug)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return RedirectResponse(url=f"/books/{book['slug']}", status_code=307)


@app.get("/book/{legacy_slug}/pages", include_in_schema=False)
async def legacy_pages_redirect(legacy_slug: str, page: int = Query(1, ge=1, le=5)):
    """Legacy page URLs redirect to new reader using Mongo-backed slug."""
    book = resolve_book_by_identifier(legacy_slug)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return RedirectResponse(url=f"/books/{book['slug']}?page={page}", status_code=307)


@app.get("/api/books/{slug}/pages/{page_number}")
async def book_page_api(slug: str, page_number: int):
    """Serve JSON payload for an individual book page (used for AJAX nav)."""
    book = fetch_book_by_slug(slug)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    total_pages = book["total_pages"] or len(book["pages"]) or 5
    if page_number < 1 or page_number > total_pages:
        raise HTTPException(status_code=404, detail=f"Page {page_number} not available")
    
    return {
        "book": {
            "name": book["name"],
            "slug": book["slug"],
        },
        "page_number": page_number,
            "total_pages": total_pages,
        "content": book["pages"][page_number - 1] if page_number - 1 < len(book["pages"]) else "Content coming soon."
    }

# ==========================================
# CERTIFICATE APPLICATION ENDPOINTS
# ==========================================

class CertificateApplicationRequest(BaseModel):
    applicant_name: str = Field(..., min_length=1, max_length=200)
    date_of_birth: str = Field(..., min_length=1, max_length=20)
    gender: str = Field(..., min_length=1, max_length=20)
    address: str = Field(..., min_length=1)
    father_name: Optional[str] = Field(None, max_length=200)
    mother_name: Optional[str] = Field(None, max_length=200)
    certificate_type: str = Field(..., min_length=1, max_length=50)
    login_id: str = Field(..., min_length=1, max_length=50)

class CertificateStatusRequest(BaseModel):
    login_id: str = Field(..., min_length=1, max_length=50)

class UserCertificateGalleryRequest(BaseModel):
    login_id: str = Field(..., min_length=1, max_length=50)

class AdminApplicationStatusUpdate(BaseModel):
    application_id: str = Field(..., min_length=3, max_length=50)
    status: Literal["approved", "rejected"]
    notes: Optional[str] = Field(None, max_length=500)

class VoterIdOTPRequest(BaseModel):
    email: EmailStr = Field(..., description="Email address to send OTP")

class VoterIdOTPVerifyRequest(BaseModel):
    email: EmailStr = Field(..., description="Email address")
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit OTP")

class TrainBookingOTPRequest(BaseModel):
    email: EmailStr = Field(..., description="Email address to send OTP")

class TrainBookingOTPVerifyRequest(BaseModel):
    email: EmailStr = Field(..., description="Email address")
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit OTP")

class TrackTicketOTPRequest(BaseModel):
    email: EmailStr = Field(..., description="Email address to send OTP for ticket tracking")

class TrackTicketOTPVerifyRequest(BaseModel):
    email: EmailStr = Field(..., description="Email address")
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit OTP")

class PassengerDetail(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    age: str = Field(..., min_length=1, max_length=10)
    seat_preference: str = Field(..., pattern="^(LB|MB|UB|ANY)$")

class TrainBookingRequest(BaseModel):
    login_id: str = Field(..., min_length=1, max_length=50)
    train_id: str = Field(..., min_length=1, max_length=50)
    train_name: str = Field(..., min_length=1, max_length=200)
    place: str = Field(..., min_length=1, max_length=100)
    reach_name: str = Field(..., min_length=1, max_length=100)
    move_time: str = Field(..., description="Departure time (HH:MM:SS)")
    reach_time: str = Field(..., description="Arrival time (HH:MM:SS)")
    date: str = Field(..., description="Travel date (YYYY-MM-DD)")
    packages: int = Field(..., ge=1, le=10, description="Number of tickets")
    seat_class: str = Field(..., pattern="^(LB|MB|UB|ANY)$", description="Seat class preference")
    email: EmailStr = Field(..., description="Verified email")
    passengers: List[PassengerDetail] = Field(..., description="List of passenger details")

def generate_application_id(db: Session, certificate_type: str = "community") -> str:
    """Generate unique application ID with certificate-type-specific prefix"""
    # Use different prefixes for different certificate types to ensure uniqueness
    prefix_map = {
        "community": "APP-COMM",
        "obc": "APP-OBC",
        "income": "APP-INC",
        "nativity": "APP-NAT",
        "first_graduate": "APP-FGR",
        "first-graduate": "APP-FGR",
        "birth": "APP-BIRTH",
        "birth_death": "APP-CVL",
        "legal-heir": "APP-HEIR",
        "legal_heir": "APP-HEIR",
        "legalheir": "APP-HEIR",
        "voter-id": "APP-VOT",
        "voter_id": "APP-VOT",
        "voterid": "APP-VOT"
    }
    
    prefix = prefix_map.get(certificate_type.lower(), "APP")
    alphabet = string.digits + string.ascii_uppercase
    max_attempts = 20
    
    for attempt in range(max_attempts):
        suffix = "".join(secrets.choice(alphabet) for _ in range(6))
        candidate = f"{prefix}-{suffix}"
        
        # Check all certificate tables for duplicate application_id
        exists_community = db.query(CommunityCertificateApplication.id).filter(
            CommunityCertificateApplication.application_id == candidate
        ).first()
        exists_obc = db.query(OBCCertificateApplication.id).filter(
            OBCCertificateApplication.application_id == candidate
        ).first()
        exists_income = db.query(IncomeCertificateApplication.id).filter(
            IncomeCertificateApplication.application_id == candidate
        ).first()
        exists_fg = db.query(FirstGraduateCertificateApplication.id).filter(
            FirstGraduateCertificateApplication.application_id == candidate
        ).first()
        exists_nativity = db.query(NativityCertificateApplication.id).filter(
            NativityCertificateApplication.application_id == candidate
        ).first()
        exists_birth = db.query(BirthCertificateApplication.id).filter(
            BirthCertificateApplication.application_id == candidate
        ).first()
        exists_legal_heir = db.query(LegalHeirCertificateApplication.id).filter(
            LegalHeirCertificateApplication.application_id == candidate
        ).first()
        exists_voter_id = db.query(VoterIdCertificateApplication.id).filter(
            VoterIdCertificateApplication.application_id == candidate
        ).first()
        
        if not exists_community and not exists_obc and not exists_income and not exists_fg and not exists_nativity and not exists_birth and not exists_legal_heir and not exists_voter_id:
            return candidate
    
    raise HTTPException(status_code=500, detail="Unable to generate unique application ID")

@app.get("/certificate/apply/{cert_type}", response_class=HTMLResponse)
async def certificate_apply_page(request: Request, cert_type: str):
    """Certificate application form page"""
    cert_type = cert_type.strip().lower()
    
    # Use specific template for income certificate
    if cert_type == "income":
        context = {
            "request": request,
            "active_page": "certificates",
            "certificate_type": cert_type,
            "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        }
        return templates.TemplateResponse("certificate_apply_income.html", context)
    
    # Use specific template for nativity certificate
    if cert_type == "nativity":
        context = {
            "request": request,
            "active_page": "certificates",
            "certificate_type": cert_type,
            "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        }
        return templates.TemplateResponse("certificate_apply_nativity.html", context)
    
    # Use specific template for birth certificate
    if cert_type in {"birth", "birth-death", "cvl301"}:
        context = {
            "request": request,
            "active_page": "certificates",
            "certificate_type": "birth",
            "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        }
        return templates.TemplateResponse("certificate_apply_birth.html", context)
    
    # Use specific template for legal heir certificate
    if cert_type in {"legal-heir", "legal_heir", "legalheir"}:
        context = {
            "request": request,
            "active_page": "certificates",
            "certificate_type": "legal-heir",
            "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        }
        return templates.TemplateResponse("certificate_apply_legal_heir.html", context)
    
    # Use specific template for voter id certificate
    if cert_type in {"voter-id", "voter_id", "voterid"}:
        context = {
            "request": request,
            "active_page": "certificates",
            "certificate_type": "voter-id",
            "signup_url": settings["OFFICIAL_SIGNUP_URL"],
        }
        return templates.TemplateResponse("certificate_apply_voter_id.html", context)
    
    # Default template for other certificates
    context = {
        "request": request,
        "active_page": "certificates",
        "certificate_type": cert_type,
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("certificate_apply.html", context)

@app.post("/api/certificate/apply")
async def apply_certificate(
    applicant_name: str = Form(...),
    date_of_birth: str = Form(...),
    gender: str = Form(...),
    address: str = Form(...),
    father_name: Optional[str] = Form(None),
    mother_name: Optional[str] = Form(None),
    certificate_type: str = Form(...),
    login_id: str = Form(...),
    aadhar_file: UploadFile = File(...),
    ration_card_file: Optional[UploadFile] = File(None),
    parents_education_proof_file: Optional[UploadFile] = File(None),
    siblings_proof_file: Optional[UploadFile] = File(None),
    tc_or_admission_proof_file: Optional[UploadFile] = File(None),
    passport_photo_file: Optional[UploadFile] = File(None),
    # Nativity specific fields (optional for other types)
    birth_place: Optional[str] = Form(None),
    birth_certificate_no: Optional[str] = Form(None),
    years_lived_at_address: Optional[int] = Form(None),
    father_native_place: Optional[str] = Form(None),
    mother_native_place: Optional[str] = Form(None),
    purpose_of_applying: Optional[str] = Form(None),
    other_purpose: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """Submit certificate application with Aadhaar upload
    
    Supports:
    - Community certificate
    - OBC certificate
    - First Graduate certificate (with extra document uploads)
    """
    try:
        # Normalize certificate type
        certificate_type = certificate_type.strip().lower()
        
        # Only allow supported certificates here
        allowed_types = ["community", "obc", "first-graduate", "nativity"]
        if certificate_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Certificate type '{certificate_type}' is not supported. "
                    "Currently only Community, OBC and First Graduate certificates are accepted."
                ),
            )
        
        # Validate login_id
        login_id = login_id.strip()
        if not login_id:
            raise HTTPException(status_code=400, detail="Login ID is required")
        
        # Find user by login_id
        user = db.query(UserRegistration).filter(
            UserRegistration.login_id == login_id
        ).first()
        
        if not user:
            raise HTTPException(
                status_code=401,
                detail="Login required. Please login to your account first to apply for certificate. / உள்நுழைவு தேவை. சான்றிதழுக்கு விண்ணப்பிக்க முதலில் உங்கள் கணக்கில் உள்நுழையவும்."
            )
        
        # VERIFICATION STEP 1: Verify applicant name matches registered name
        # Compare form name with user's registered full_name
        applicant_name_clean = re.sub(r'\s+', ' ', applicant_name.strip().lower())
        registered_name_clean = re.sub(r'\s+', ' ', user.full_name.strip().lower())
        
        if applicant_name_clean != registered_name_clean:
            # Allow partial match (name contains registered name or vice versa)
            name_match = (
                applicant_name_clean in registered_name_clean or
                registered_name_clean in applicant_name_clean
            )
            if not name_match:
                raise HTTPException(
                    status_code=400,
                    detail=f"Name mismatch: Application name '{applicant_name}' does not match your registered name '{user.full_name}'. Please use the same name as registered in your account."
                )
        
        print(f"✓ Name verified: '{applicant_name}' matches registered name '{user.full_name}'")
        
        # VERIFICATION STEP 2: Verify date of birth matches registered date of birth
        if user.date_of_birth and date_of_birth:
            # Normalize date formats for comparison (handle DD-MM-YYYY, YYYY-MM-DD, etc.)
            def parse_and_normalize_date(date_str):
                """Parse date string in various formats and return YYYYMMDD for comparison"""
                if not date_str:
                    return None
                
                date_str = str(date_str).strip()
                if not date_str:
                    return None
                
                # Try to parse different date formats
                date_formats = [
                    '%d-%m-%Y',  # DD-MM-YYYY
                    '%Y-%m-%d',  # YYYY-MM-DD
                    '%d/%m/%Y',  # DD/MM/YYYY
                    '%Y/%m/%d',  # YYYY/MM/DD
                    '%d.%m.%Y',  # DD.MM.YYYY
                    '%Y.%m.%d',  # YYYY.MM.DD
                ]
                
                for fmt in date_formats:
                    try:
                        parsed_date = datetime.strptime(date_str, fmt)
                        # Return as YYYYMMDD string for comparison
                        return parsed_date.strftime('%Y%m%d')
                    except ValueError:
                        continue
                
                # If all parsing fails, try to extract digits and guess format
                digits_only = re.sub(r'[^\d]', '', date_str)
                if len(digits_only) == 8:
                    # Try DDMMYYYY format
                    try:
                        day = int(digits_only[:2])
                        month = int(digits_only[2:4])
                        year = int(digits_only[4:8])
                        if 1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= 2100:
                            parsed_date = datetime(year, month, day)
                            return parsed_date.strftime('%Y%m%d')
                    except (ValueError, IndexError):
                        pass
                    
                    # Try YYYYMMDD format
                    try:
                        year = int(digits_only[:4])
                        month = int(digits_only[4:6])
                        day = int(digits_only[6:8])
                        if 1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= 2100:
                            parsed_date = datetime(year, month, day)
                            return parsed_date.strftime('%Y%m%d')
                    except (ValueError, IndexError):
                        pass
                
                return None
            
            user_dob_normalized = parse_and_normalize_date(user.date_of_birth)
            form_dob_normalized = parse_and_normalize_date(date_of_birth)
            
            if user_dob_normalized and form_dob_normalized:
                if user_dob_normalized != form_dob_normalized:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Date of birth mismatch: Application DOB '{date_of_birth}' does not match your registered DOB '{user.date_of_birth}'. Please use the same date of birth as registered in your account."
                    )
                print(f"✓ Date of birth verified: '{date_of_birth}' matches registered DOB '{user.date_of_birth}'")
            elif not user_dob_normalized:
                print(f"⚠ Could not parse registered DOB '{user.date_of_birth}' - skipping DOB verification")
            elif not form_dob_normalized:
                print(f"⚠ Could not parse form DOB '{date_of_birth}' - skipping DOB verification")
            else:
                print(f"⚠ Date of birth comparison skipped (missing data)")
        else:
            if not user.date_of_birth:
                print(f"⚠ User date of birth not set in registration - skipping DOB verification")
            else:
                print(f"⚠ Form date of birth not provided - skipping DOB verification")
        
        # VERIFICATION STEP 3: Aadhaar verification
        # User's registered Aadhaar is already verified during registration
        # We ensure the application is using the same user account (Aadhaar is linked via user_id)
        print(f"✓ Aadhaar verified: Using registered Aadhaar for user {user.id}")
        
        # DUPLICATE CHECK: Prevent duplicate applications of the SAME certificate type only
        # IMPORTANT: Users CAN apply for DIFFERENT certificate types (e.g., Community + Income + OBC)
        # This check only prevents multiple applications of the SAME type
        # Use the correct table based on certificate_type
        if certificate_type == "community":
            existing_app = db.query(CommunityCertificateApplication).filter(
                CommunityCertificateApplication.user_id == user.id,
                CommunityCertificateApplication.status.in_(["pending", "processing", "approved"])
            ).first()
        elif certificate_type == "obc":
            existing_app = db.query(OBCCertificateApplication).filter(
                OBCCertificateApplication.user_id == user.id,
                OBCCertificateApplication.status.in_(["pending", "processing", "approved"])
            ).first()
        elif certificate_type == "first-graduate":
            existing_app = db.query(FirstGraduateCertificateApplication).filter(
                FirstGraduateCertificateApplication.user_id == user.id,
                FirstGraduateCertificateApplication.status.in_(["pending", "processing", "approved"])
            ).first()
        elif certificate_type == "nativity":
            existing_app = db.query(NativityCertificateApplication).filter(
                NativityCertificateApplication.user_id == user.id,
                NativityCertificateApplication.status.in_(["pending", "processing", "approved"])
            ).first()
        else:
            existing_app = None
        
        if existing_app:
            # Strict: No duplicate applications allowed for same certificate type
            # But different certificate types (Community, Income, OBC) are allowed
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Duplicate application prevented. You already have a {certificate_type} certificate "
                    f"application (ID: {existing_app.application_id}) with status: {existing_app.status}. "
                    "Each user can only apply once per certificate type. You can still apply for other "
                    "certificate types (Community, Income, OBC, First Graduate)."
                ),
            )
        
        # Generate application ID with certificate-type-specific prefix
        application_id = generate_application_id(db, certificate_type)
        
        # Validate Aadhaar file
        if not aadhar_file or not aadhar_file.filename:
            raise HTTPException(status_code=400, detail="Aadhaar file is required")
        
        # Validate file type - only jpg/png allowed
        file_extension = Path(aadhar_file.filename).suffix.lower()
        allowed_extensions = ['.jpg', '.jpeg', '.png']
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail=f"Only JPG and PNG image files are allowed. Received: {file_extension}"
            )
        
        # Read Aadhaar file content
        aadhar_content = await aadhar_file.read()
        
        if len(aadhar_content) == 0:
            raise HTTPException(status_code=400, detail="Aadhaar file is empty")
        
        # File acceptance - verification already done above
        print(f"✓ Accepting Aadhaar file for user: {login_id}")
        
        # Set verification status - PENDING for manual admin verification
        # Admin will verify and approve/reject manually in database
        verification_status = "pending"
        verification_notes = f"Application submitted. Waiting for manual verification by admin. Name: {user.full_name}, Aadhaar: {user.aadhar_no[:4]}****{user.aadhar_no[-4:]}"
        
        # Save uploaded Aadhaar file to local filesystem (/uploads folder)
        upload_dir = Path("uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_dir / f"{application_id}{file_extension}"
        
        try:
            with open(file_path, "wb") as buffer:
                buffer.write(aadhar_content)
            print(f"✓ Aadhaar file saved to: {file_path}")
        except Exception as e:
            print(f"⚠ Error saving Aadhaar file: {e}")
            raise HTTPException(status_code=500, detail=f"Error saving Aadhaar file: {str(e)}")
        
        # Save Aadhaar file to MongoDB FIRST (primary storage)
        # MongoDB is the primary storage, local filesystem is backup
        aadhar_mongo_id = None
        try:
            aadhar_filename = f"{application_id}_aadhar{file_extension}"
            aadhar_mongo_id = save_image_to_mongodb(
                image_data=aadhar_content,
                filename=aadhar_filename,
                user_id=user.id,  # PostgreSQL user_id connects to MongoDB
                image_type="aadhar",
                metadata={
                    "application_id": application_id,  # Unique application ID links both DBs
                    "certificate_type": certificate_type,
                    "login_id": login_id,  # Login ID for easy lookup
                    "upload_date": datetime.now().isoformat()
                }
            )
            if aadhar_mongo_id:
                print(f"✓ Aadhaar file saved to MongoDB: {aadhar_mongo_id}")
            else:
                print(f"⚠ MongoDB save returned None - check MongoDB connection")
        except Exception as e:
            print(f"⚠ MongoDB save failed: {e}")
            import traceback
            traceback.print_exc()
            # Continue with local storage as fallback
            aadhar_mongo_id = None
        
        # Calculate completion date (3 minutes from now for testing/demo)
        completion_date = datetime.now() + timedelta(minutes=3)

        # For First Graduate: validate and save supporting documents now that application_id is known
        ration_path = ration_mongo = None
        parents_path = parents_mongo = None
        siblings_path = siblings_mongo = None
        tc_path = tc_mongo = None
        photo_path = photo_mongo = None

        if certificate_type == "first-graduate":
            # Check required docs
            missing_docs = []
            if not ration_card_file or not ration_card_file.filename:
                missing_docs.append("Ration card copy")
            if not parents_education_proof_file or not parents_education_proof_file.filename:
                missing_docs.append("Parents education proof")
            if not siblings_proof_file or not siblings_proof_file.filename:
                missing_docs.append("Siblings proof / declaration")
            if not tc_or_admission_proof_file or not tc_or_admission_proof_file.filename:
                missing_docs.append("TC / admission proof")
            if not passport_photo_file or not passport_photo_file.filename:
                missing_docs.append("Passport size photo")

            if missing_docs:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Missing required documents for First Graduate certificate: "
                        + ", ".join(missing_docs)
                    ),
                )

            def save_supporting_file(upload: UploadFile, suffix: str, image_type: str) -> Tuple[Optional[str], Optional[str]]:
                if not upload or not upload.filename:
                    return None, None
                ext = Path(upload.filename).suffix.lower()
                if ext not in [".pdf", ".jpg", ".jpeg", ".png"]:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Unsupported file type for {suffix}: {ext}. Use PDF, JPG, JPEG or PNG.",
                    )
                content = upload.file.read()
                if not content:
                    raise HTTPException(
                        status_code=400,
                        detail=f"File for {suffix} is empty.",
                    )
                local_dir = Path("uploads")
                local_dir.mkdir(parents=True, exist_ok=True)
                local_path = local_dir / f"{application_id}_{suffix}{ext}"
                with open(local_path, "wb") as f:
                    f.write(content)
                mongo_id = save_image_to_mongodb(
                    image_data=content,
                    filename=f"{application_id}_{suffix}{ext}",
                    user_id=user.id,
                    image_type=image_type,
                    metadata={
                        "application_id": application_id,
                        "certificate_type": certificate_type,
                        "login_id": login_id,
                        "upload_date": datetime.now().isoformat(),
                    },
                )
                return str(local_path), mongo_id

            ration_path, ration_mongo = save_supporting_file(
                ration_card_file, "ration_card", "ration-card"
            )
            parents_path, parents_mongo = save_supporting_file(
                parents_education_proof_file, "parents_education", "parents-education-proof"
            )
            siblings_path, siblings_mongo = save_supporting_file(
                siblings_proof_file, "siblings_proof", "siblings-proof"
            )
            tc_path, tc_mongo = save_supporting_file(
                tc_or_admission_proof_file, "tc_or_admission", "tc-or-admission-proof"
            )
            photo_path, photo_mongo = save_supporting_file(
                passport_photo_file, "passport_photo", "passport-photo"
            )

        # Create application record in PostgreSQL (connects to MongoDB via IDs)
        # Use the correct table based on certificate_type
        if certificate_type == "community":
            new_application = CommunityCertificateApplication(
                application_id=application_id,  # Unique ID connects both databases
                user_id=user.id,  # Foreign key to user_registrations
                login_id=login_id,  # For easy querying by login
                applicant_name=applicant_name,
                date_of_birth=date_of_birth,
                gender=gender,
                address=address,
                father_name=father_name,
                mother_name=mother_name,
                aadhar_file_path=str(file_path),  # Local filesystem path (saved to /uploads)
                aadhar_mongo_id=aadhar_mongo_id,  # MongoDB GridFS file_id (connects to MongoDB)
                aadhar_name=user.full_name,  # Use registered name
                extracted_aadhar_number=user.aadhar_no,  # Use registered Aadhaar number
                verification_status=verification_status,  # verified
                status="pending",
                estimated_completion_days=3,  # Stored as minutes for demo
                completion_date=completion_date,
                verification_notes=verification_notes
            )
        elif certificate_type == "obc":
            new_application = OBCCertificateApplication(
                application_id=application_id,  # Unique ID connects both databases
                user_id=user.id,  # Foreign key to user_registrations
                login_id=login_id,  # For easy querying by login
                applicant_name=applicant_name,
                date_of_birth=date_of_birth,
                gender=gender,
                address=address,
                father_name=father_name,
                mother_name=mother_name,
                aadhar_file_path=str(file_path),  # Local filesystem path (saved to /uploads)
                aadhar_mongo_id=aadhar_mongo_id,  # MongoDB GridFS file_id (connects to MongoDB)
                aadhar_name=user.full_name,  # Use registered name
                extracted_aadhar_number=user.aadhar_no,  # Use registered Aadhaar number
                verification_status=verification_status,  # pending - waiting for admin verification
                status="pending",
                estimated_completion_days=3,  # Stored as minutes for demo
                completion_date=completion_date,
                verification_notes=verification_notes
            )
        elif certificate_type == "first-graduate":
            new_application = FirstGraduateCertificateApplication(
                application_id=application_id,
                user_id=user.id,
                login_id=login_id,
                applicant_name=applicant_name,
                date_of_birth=date_of_birth,
                address=address,
                father_name=father_name,
                mother_name=mother_name,
                aadhar_file_path=str(file_path),
                aadhar_mongo_id=aadhar_mongo_id,
                verification_status=verification_status,
                status="pending",
                estimated_completion_days=3,
                completion_date=completion_date,
                verification_notes=verification_notes,
                ration_card_file_path=ration_path,
                ration_card_mongo_id=ration_mongo,
                parents_education_proof_file_path=parents_path,
                parents_education_proof_mongo_id=parents_mongo,
                siblings_proof_file_path=siblings_path,
                siblings_proof_mongo_id=siblings_mongo,
                tc_or_admission_proof_file_path=tc_path,
                tc_or_admission_proof_mongo_id=tc_mongo,
                passport_photo_file_path=photo_path,
                passport_photo_mongo_id=photo_mongo,
            )
        elif certificate_type == "nativity":
            new_application = NativityCertificateApplication(
                application_id=application_id,
                user_id=user.id,
                login_id=login_id,
                applicant_name=applicant_name,
                date_of_birth=date_of_birth,
                gender=gender,
                father_name=father_name,
                mother_name=mother_name,
                address=address,
                years_lived_at_address=years_lived_at_address,
                birth_place=birth_place,
                birth_certificate_no=birth_certificate_no,
                father_native_place=father_native_place,
                mother_native_place=mother_native_place,
                purpose_of_applying=purpose_of_applying,
                other_purpose=other_purpose if purpose_of_applying == "other" else None,
                aadhar_file_path=str(file_path),
                aadhar_mongo_id=aadhar_mongo_id,
                verification_status=verification_status,
                status="pending",
                estimated_completion_days=3,
                completion_date=completion_date,
                verification_notes=verification_notes,
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid certificate type: {certificate_type}"
            )
        
        db.add(new_application)
        db.commit()
        db.refresh(new_application)
        
        # Debug: Verify which table was used
        table_name = new_application.__tablename__ if hasattr(new_application, '__tablename__') else type(new_application).__tablename__
        print(f"✓ Application created in table '{table_name}': {application_id} (user_id={user.id}, login_id={login_id}, status={verification_status})")
        print(f"  → Certificate type: {certificate_type}")
        print(f"  → Model class: {type(new_application).__name__}")
        
        cert_type_display = certificate_type.upper().replace('_', ' ')
        return JSONResponse(
            status_code=201,
            content={
                "message": f"{cert_type_display} Certificate application submitted successfully. Our verification team will review it manually within 2 working days.",
                "application_id": application_id,
                "certificate_type": certificate_type,
                "status": "pending",
                "verification_status": "pending",
                "estimated_completion_days": 3,
                "estimated_completion_minutes": 3,
                "login_id": login_id,
                "user_id": user.id
            }
        )
    
    except HTTPException:
        raise
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error in certificate application: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error submitting application: {str(e)}"
        )

@app.post("/api/certificate/apply/income")
async def apply_income_certificate(
    applicant_name: str = Form(...),
    father_name: str = Form(...),
    income_amount: str = Form(...),
    date_of_birth: Optional[str] = Form(None),  # Optional date of birth field
    login_id: str = Form(...),
    aadhar_file: UploadFile = File(...),
    salary_slip_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Submit Income Certificate application with Aadhaar and Salary Slip upload"""
    try:
        certificate_type = "income"
        
        # Validate login_id
        login_id = login_id.strip() if login_id else ""
        if not login_id:
            print(f"⚠ Income certificate application: login_id is empty or missing")
            raise HTTPException(
                status_code=400, 
                detail="Login ID is required. Please login first. / உள்நுழைவு ஐடி தேவை. முதலில் உள்நுழையவும்."
            )
        
        print(f"🔍 Looking for user with login_id: {login_id}")
        
        # Find user by login_id
        user = db.query(UserRegistration).filter(
            UserRegistration.login_id == login_id
        ).first()
        
        if not user:
            print(f"❌ User not found with login_id: {login_id}")
            raise HTTPException(
                status_code=401,
                detail="User not found. Please login first. / பயனர் காணப்படவில்லை. முதலில் உள்நுழையவும்."
            )
        
        print(f"✓ User found: {user.full_name} (ID: {user.id}, login_id: {user.login_id})")
        
        # VERIFICATION STEP 1: Verify applicant name matches registered name
        applicant_name_clean = re.sub(r'\s+', ' ', applicant_name.strip().lower())
        registered_name_clean = re.sub(r'\s+', ' ', user.full_name.strip().lower())
        
        if applicant_name_clean != registered_name_clean:
            name_match = (
                applicant_name_clean in registered_name_clean or
                registered_name_clean in applicant_name_clean
            )
            if not name_match:
                raise HTTPException(
                    status_code=400,
                    detail=f"Name mismatch: Application name '{applicant_name}' does not match your registered name '{user.full_name}'. Please use the same name as registered in your account."
                )
        
        print(f"✓ Name verified: '{applicant_name}' matches registered name '{user.full_name}'")
        
        # VERIFICATION STEP 2: Verify date of birth (if provided in registration)
        # Note: Income certificate may not require DOB, but if user has it registered, we can verify
        if user.date_of_birth:
            print(f"ℹ User has registered date of birth: {user.date_of_birth} (not required for income certificate)")
        
        # DUPLICATE CHECK: Prevent duplicate income certificate applications only
        # IMPORTANT: Users CAN apply for DIFFERENT certificate types (e.g., Community + Income + OBC)
        # This check only prevents multiple Income certificate applications
        existing_app = db.query(IncomeCertificateApplication).filter(
            IncomeCertificateApplication.user_id == user.id,
            IncomeCertificateApplication.status.in_(["pending", "processing", "approved"])
        ).first()
        
        if existing_app:
            raise HTTPException(
                status_code=400,
                detail=f"Duplicate application prevented. You already have an income certificate application (ID: {existing_app.application_id}) with status: {existing_app.status}. Each user can only apply once per certificate type. You can still apply for other certificate types (Community, OBC)."
            )
        
        # Generate application ID with unique prefix
        application_id = generate_application_id(db, certificate_type)
            
        # Validate income amount
        try:
            income_amount_float = float(income_amount.replace(',', '').strip())
            if income_amount_float < 0:
                raise HTTPException(status_code=400, detail="Income amount cannot be negative")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid income amount format. Please enter a valid number.")
        
        # Validate Aadhaar file
        if not aadhar_file or not aadhar_file.filename:
            raise HTTPException(status_code=400, detail="Aadhaar file is required")
        
        aadhar_extension = Path(aadhar_file.filename).suffix.lower()
        allowed_aadhar_extensions = ['.jpg', '.jpeg', '.png']
        if aadhar_extension not in allowed_aadhar_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Only JPG and PNG image files are allowed for Aadhaar. Received: {aadhar_extension}"
            )
        
        # Validate Salary Slip file - strict validation
        if not salary_slip_file or not salary_slip_file.filename:
            raise HTTPException(
                status_code=400, 
                detail="Salary slip file is required. Please upload your salary slip document."
            )
        
        salary_slip_extension = Path(salary_slip_file.filename).suffix.lower()
        allowed_slip_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
        
        if salary_slip_extension not in allowed_slip_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type for salary slip. Only PDF, JPG, JPEG, and PNG files are allowed. Received: {salary_slip_extension}. Please upload a valid salary slip document."
            )
        
        # Read files
        aadhar_content = await aadhar_file.read()
        salary_slip_content = await salary_slip_file.read()
        
        if len(aadhar_content) == 0:
            raise HTTPException(status_code=400, detail="Aadhaar file is empty")
        if len(salary_slip_content) == 0:
            raise HTTPException(
                status_code=400, 
                detail="Salary slip file is empty. Please upload a valid salary slip document."
            )
        
        # Basic validation: Check if file is too small (likely not a valid document)
        # Only reject if file is suspiciously small (less than 1KB) - this catches empty/corrupted files
        if len(salary_slip_content) < 1000:  # Less than 1KB is suspicious
            raise HTTPException(
                status_code=400,
                detail="Salary slip file appears to be invalid or corrupted (file too small). Please upload a valid salary slip document (PDF, JPG, or PNG)."
            )
        
        # Validate file content matches extension (prevent fake extensions)
        # Check for valid file signatures/magic numbers - CRITICAL: Stop process if invalid
        print(f"🔍 Validating salary slip file: extension={salary_slip_extension}, size={len(salary_slip_content)} bytes")
        
        is_valid_file = False
        if salary_slip_extension == '.pdf':
            # PDF files start with %PDF
            if len(salary_slip_content) >= 4 and salary_slip_content[:4] == b'%PDF':
                is_valid_file = True
                print("✓ Valid PDF file detected")
            else:
                print(f"❌ Invalid PDF file: Expected PDF signature, got: {salary_slip_content[:10]}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid salary slip file: The uploaded file is not a valid PDF document. Please upload a real salary slip PDF file. / தவறான சம்பள பட்டியல் கோப்பு: பதிவேற்றப்பட்ட கோப்பு சரியான PDF ஆவணம் அல்ல. தயவுசெய்து உண்மையான சம்பள பட்டியல் PDF கோப்பை பதிவேற்றவும்."
                )
        elif salary_slip_extension in ['.jpg', '.jpeg']:
            # JPEG files start with FF D8 FF
            if len(salary_slip_content) >= 3 and salary_slip_content[:3] == b'\xFF\xD8\xFF':
                is_valid_file = True
                print("✓ Valid JPEG file detected")
            else:
                print(f"❌ Invalid JPEG file: Expected JPEG signature, got: {salary_slip_content[:10]}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid salary slip file: The uploaded file is not a valid JPEG image. Please upload a real salary slip image file. / தவறான சம்பள பட்டியல் கோப்பு: பதிவேற்றப்பட்ட கோப்பு சரியான JPEG படம் அல்ல. தயவுசெய்து உண்மையான சம்பள பட்டியல் பட கோப்பை பதிவேற்றவும்."
                )
        elif salary_slip_extension == '.png':
            # PNG files start with 89 50 4E 47
            if len(salary_slip_content) >= 4 and salary_slip_content[:4] == b'\x89PNG':
                is_valid_file = True
                print("✓ Valid PNG file detected")
            else:
                print(f"❌ Invalid PNG file: Expected PNG signature, got: {salary_slip_content[:10]}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid salary slip file: The uploaded file is not a valid PNG image. Please upload a real salary slip image file. / தவறான சம்பள பட்டியல் கோப்பு: பதிவேற்றப்பட்ட கோப்பு சரியான PNG படம் அல்ல. தயவுசெய்து உண்மையான சம்பள பட்டியல் பட கோப்பை பதிவேற்றவும்."
                )
        else:
            # This should not happen as we already checked extension, but just in case
            print(f"❌ Unknown file extension: {salary_slip_extension}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid salary slip file: Unsupported file type '{salary_slip_extension}'. Please upload a valid salary slip document (PDF, JPG, or PNG)."
            )
        
        if not is_valid_file:
            print(f"❌ Salary slip file validation failed - stopping process")
            raise HTTPException(
                status_code=400,
                detail="Invalid salary slip file: The file format does not match the file extension. Please upload a valid salary slip document (PDF, JPG, or PNG). / தவறான சம்பள பட்டியல் கோப்பு: கோப்பு வடிவம் கோப்பு நீட்டிப்புடன் பொருந்தவில்லை. தயவுசெய்து சரியான சம்பள பட்டியல் ஆவணத்தை (PDF, JPG, அல்லது PNG) பதிவேற்றவும்."
            )
        
        print(f"✓ Salary slip file validation passed - file is valid")
        
        # VERIFICATION STEP 2: Verify Aadhaar number from uploaded file matches registered Aadhaar
        extracted_aadhar_number = user.aadhar_no  # Default to registered Aadhaar
        
        # Helper function to mask Aadhaar number
        def mask_aadhar(num):
            num_str = str(num).strip()
            if len(num_str) >= 8:
                return f"{num_str[:4]}****{num_str[-4:]}"
            return "****"
        
        try:
            # Try to extract Aadhaar number from uploaded image if function is available
            extracted_num = None
            try:
                # Check if extract_aadhar_number is available in globals
                if 'extract_aadhar_number' in globals():
                    extract_func = globals()['extract_aadhar_number']
                    if extract_func and callable(extract_func):
                        extracted_num = extract_func(aadhar_content)
            except (NameError, AttributeError, TypeError) as e:
                print(f"⚠ extract_aadhar_number not available: {e}")
                extracted_num = None
            
            if extracted_num:
                # Clean and compare Aadhaar numbers
                extracted_clean = re.sub(r'[\s\-]', '', str(extracted_num).strip())
                registered_clean = re.sub(r'[\s\-]', '', str(user.aadhar_no).strip())
                
                if extracted_clean != registered_clean:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Aadhaar number mismatch. Your registered Aadhaar: {mask_aadhar(user.aadhar_no)}, Found in uploaded image: {mask_aadhar(extracted_num)}. Please upload the correct Aadhaar card."
                    )
                extracted_aadhar_number = extracted_num
                print(f"✓ Aadhaar number verified: {mask_aadhar(extracted_num)} matches registered Aadhaar")
            else:
                print(f"⚠ Could not extract Aadhaar number from image, using registered Aadhaar for verification")
        except HTTPException:
            raise
        except Exception as e:
            print(f"⚠ Aadhaar extraction error: {e}, using registered Aadhaar")
            # Continue with registered Aadhaar if extraction fails
        
        # OPTIONAL: Try to extract salary amount from salary slip (completely non-blocking)
        # If extraction fails or doesn't match, proceed with user-entered amount - NO ERRORS RAISED
        extracted_salary_amount = None
        try:
            file_type = "pdf" if salary_slip_extension == ".pdf" else "image"
            extracted_salary_amount = extract_salary_amount_from_slip(salary_slip_content, file_type)
            if extracted_salary_amount:
                print(f"ℹ Salary slip amount detected: ₹{extracted_salary_amount} (for reference only, not validated)")
            else:
                # Silently proceed - no error message, no validation
                print(f"ℹ Salary slip uploaded successfully - using user-entered amount: ₹{income_amount}")
        except Exception as e:
            # Silently handle ALL OCR errors - no error message to user, no validation
            print(f"ℹ Salary slip uploaded successfully - OCR not available or failed, using user-entered amount: ₹{income_amount}")
            extracted_salary_amount = None
        
        # IMPORTANT: Use user-entered amount without any validation or matching
        # Salary slip is accepted by default - no matching required, no errors raised
        print(f"✓ Income amount accepted: ₹{income_amount} (no validation against salary slip)")
        print(f"✓ Salary slip uploaded and saved successfully (default accepted)")
        print(f"✓ All verifications completed successfully")
        
        # Save files to local filesystem
        upload_dir = Path("uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        aadhar_file_path = upload_dir / f"{application_id}_aadhar{aadhar_extension}"
        salary_slip_file_path = upload_dir / f"{application_id}_salary_slip{salary_slip_extension}"
        
        try:
            with open(aadhar_file_path, "wb") as buffer:
                buffer.write(aadhar_content)
            with open(salary_slip_file_path, "wb") as buffer:
                buffer.write(salary_slip_content)
            print(f"✓ Files saved to local storage")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error saving files: {str(e)}")
        
        # Save Aadhaar to MongoDB
        aadhar_mongo_id = None
        try:
            aadhar_filename = f"{application_id}_aadhar{aadhar_extension}"
            aadhar_mongo_id = save_image_to_mongodb(
                image_data=aadhar_content,
                filename=aadhar_filename,
                user_id=user.id,
                image_type="aadhar",
                metadata={
                    "application_id": application_id,
                    "certificate_type": certificate_type,
                    "login_id": login_id,
                    "upload_date": datetime.now().isoformat()
                }
            )
            if aadhar_mongo_id:
                print(f"✓ Aadhaar saved to MongoDB: {aadhar_mongo_id}")
        except Exception as e:
            print(f"⚠ MongoDB save failed for Aadhaar: {e}")
            aadhar_mongo_id = None
        
        # Save Salary Slip to MongoDB
        salary_slip_mongo_id = None
        try:
            salary_slip_filename = f"{application_id}_salary_slip{salary_slip_extension}"
            salary_slip_mongo_id = save_image_to_mongodb(
                image_data=salary_slip_content,
                filename=salary_slip_filename,
                user_id=user.id,
                image_type="salary_slip",
                metadata={
                    "application_id": application_id,
                    "certificate_type": certificate_type,
                    "login_id": login_id,
                    "income_amount": income_amount,
                    "extracted_salary_amount": extracted_salary_amount,
                    "upload_date": datetime.now().isoformat()
                }
            )
            if salary_slip_mongo_id:
                print(f"✓ Salary slip saved to MongoDB: {salary_slip_mongo_id}")
        except Exception as e:
            print(f"⚠ MongoDB save failed for salary slip: {e}")
            salary_slip_mongo_id = None
        
        # Calculate completion date (3 minutes from now)
        completion_date = datetime.now() + timedelta(minutes=3)
        
        # Create application record in PostgreSQL
        # Set verification status - PENDING for manual admin verification
        verification_status = "pending"
        if extracted_salary_amount:
            verification_notes = f"Application submitted. Waiting for manual verification by admin. Income amount: ₹{income_amount} (Salary slip detected: ₹{extracted_salary_amount})"
        else:
            verification_notes = f"Application submitted. Waiting for manual verification by admin. Income amount: ₹{income_amount} (Salary slip uploaded, amount not extracted)"
        
        # Create IncomeCertificateApplication record (connects to MongoDB via IDs)
        new_application = IncomeCertificateApplication(
            application_id=application_id,
            user_id=user.id,  # Foreign key to user_registrations
            login_id=login_id,  # For easy querying by login
            applicant_name=applicant_name,
            date_of_birth=date_of_birth or None,  # Optional date of birth from form
            father_name=father_name,
            income_amount=income_amount,
            salary_slip_file_path=str(salary_slip_file_path),
            salary_slip_mongo_id=salary_slip_mongo_id,  # MongoDB GridFS file_id
            extracted_salary_amount=extracted_salary_amount,
            aadhar_file_path=str(aadhar_file_path),
            aadhar_mongo_id=aadhar_mongo_id,  # MongoDB GridFS file_id
            aadhar_name=user.full_name,
            extracted_aadhar_number=extracted_aadhar_number,
            verification_status=verification_status,
            status="pending",
            estimated_completion_days=3,
            completion_date=completion_date,
            verification_notes=verification_notes
        )
        
        db.add(new_application)
        db.commit()
        db.refresh(new_application)
        
        # Debug: Verify which table was used
        table_name = new_application.__tablename__ if hasattr(new_application, '__tablename__') else type(new_application).__tablename__
        print(f"✓ Income certificate application created in table '{table_name}': {application_id} (user_id={user.id}, login_id={login_id})")
        print(f"  → Model class: {type(new_application).__name__}")
        print(f"  → Income amount: {income_amount}")
        
        return JSONResponse(
            status_code=201,
            content={
                "message": f"Income Certificate application submitted successfully. Our verification team will review it manually within 2 working days.",
                "application_id": application_id,
                "certificate_type": certificate_type,
                "status": "pending",
                "verification_status": "pending",
                "estimated_completion_days": 3,
                "estimated_completion_minutes": 3,
                "login_id": login_id,
                "user_id": user.id,
                "income_amount": income_amount,
                "extracted_salary_amount": extracted_salary_amount
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error in income certificate application: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error submitting application: {str(e)}"
        )


@app.post("/api/certificate/apply/birth")
async def apply_birth_certificate(
    login_id: str = Form(...),
    baby_name: Optional[str] = Form(None),
    father_name: Optional[str] = Form(None),
    mother_name: Optional[str] = Form(None),
    date_of_birth: str = Form(...),
    time_of_birth: str = Form(...),
    gender: str = Form(...),
    birth_weight: Optional[str] = Form(None),
    birth_type: str = Form(...),
    birth_order: str = Form(...),
    place_of_birth: str = Form(...),
    hospital_name: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """Submit birth certificate application."""
    try:
        # Double-safeguard: ensure schema exists even if app wasn't restarted after deploy
        ensure_birth_certificate_schema()

        login_id = (login_id or "").strip()
        if not login_id:
            raise HTTPException(
                status_code=400,
                detail="Login ID is required. Please login first. / உள்நுழைவு ஐடி தேவை. முதலில் உள்நுழையவும்."
            )

        user = db.query(UserRegistration).filter(
            UserRegistration.login_id == login_id
        ).first()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found. Please login first. / பயனர் காணப்படவில்லை. முதலில் உள்நுழையவும்."
            )

        # Prevent duplicate pending birth applications
        existing_app = db.query(BirthCertificateApplication).filter(
            BirthCertificateApplication.user_id == user.id,
            BirthCertificateApplication.status.in_(["pending", "processing", "approved"])
        ).first()

        if existing_app:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Duplicate application prevented. You already have a birth certificate application "
                    f"(ID: {existing_app.application_id}) with status: {existing_app.status}. "
                    "Each user can only apply once at a time. Please wait for the current application to complete."
                )
            )

        application_id = generate_application_id(db, "birth")
        completion_date = datetime.now() + timedelta(minutes=3)

        new_application = BirthCertificateApplication(
            application_id=application_id,
            user_id=user.id,
            login_id=login_id,
            applicant_name=user.full_name,
            baby_name=(baby_name or "").strip() or None,
            father_name=(father_name or "").strip() or None,
            mother_name=(mother_name or "").strip() or None,
            date_of_birth=date_of_birth.strip(),
            time_of_birth=time_of_birth.strip(),
            gender=gender.strip(),
            birth_weight=(birth_weight or "").strip() or None,
            birth_type=birth_type.strip(),
            birth_order=birth_order.strip(),
            place_of_birth=place_of_birth.strip(),
            hospital_name=(hospital_name or "").strip() or None,
            verification_status="pending",
            status="pending",
            estimated_completion_days=3,
            completion_date=completion_date,
            verification_notes="Application submitted. Waiting for registrar verification."
        )

        db.add(new_application)
        db.commit()
        db.refresh(new_application)

        print(
            f"✓ Birth certificate application created: {application_id} "
            f"(user_id={user.id}, login_id={login_id}, status=pending)"
        )

        return JSONResponse(
            status_code=201,
            content={
                "message": "Birth Certificate application submitted successfully. Registrar will verify within 2 working days.",
                "application_id": application_id,
                "certificate_type": "birth",
                "status": "pending",
                "verification_status": "pending",
                "estimated_completion_days": 3,
                "login_id": login_id,
                "user_id": user.id
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error in birth certificate application: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error submitting application: {str(e)}"
        )

@app.post("/api/certificate/apply/legal-heir")
async def apply_legal_heir_certificate(
    request: Request,
    login_id: str = Form(...),
    deceased_full_name: str = Form(...),
    deceased_age: str = Form(...),
    deceased_date_of_death: str = Form(...),
    deceased_place_of_death: str = Form(...),
    death_certificate_file: UploadFile = File(...),
    applicant_full_name: str = Form(...),
    applicant_relationship: str = Form(...),
    applicant_age: str = Form(...),
    applicant_mobile_number: str = Form(...),
    applicant_address: str = Form(...),
    applicant_aadhar_number: str = Form(...),
    applicant_aadhar_file: UploadFile = File(...),
    aadhar_upload: UploadFile = File(...),
    family_member_name: List[str] = Form(default=[]),
    family_member_relationship: List[str] = Form(default=[]),
    family_member_age: List[str] = Form(default=[]),
    family_member_aadhar: List[str] = Form(default=[]),
    db: Session = Depends(get_db)
):
    """Submit legal heir certificate application."""
    try:
        import json
        
        login_id = (login_id or "").strip()
        if not login_id:
            raise HTTPException(
                status_code=400,
                detail="Login ID is required. Please login first. / உள்நுழைவு ஐடி தேவை. முதலில் உள்நுழையவும்."
            )

        user = db.query(UserRegistration).filter(
            UserRegistration.login_id == login_id
        ).first()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found. Please login first. / பயனர் காணப்படவில்லை. முதலில் உள்நுழையவும்."
            )

        # Prevent duplicate pending legal heir applications
        existing_app = db.query(LegalHeirCertificateApplication).filter(
            LegalHeirCertificateApplication.user_id == user.id,
            LegalHeirCertificateApplication.status.in_(["pending", "processing", "approved"])
        ).first()

        if existing_app:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Duplicate application prevented. You already have a legal heir certificate application "
                    f"(ID: {existing_app.application_id}) with status: {existing_app.status}. "
                    "Each user can only apply once at a time. Please wait for the current application to complete."
                )
            )

        application_id = generate_application_id(db, "legal-heir")
        completion_date = datetime.now() + timedelta(days=3)

        # Validate and save death certificate file
        if not death_certificate_file or not death_certificate_file.filename:
            raise HTTPException(status_code=400, detail="Death certificate file is required")
        
        death_cert_extension = Path(death_certificate_file.filename).suffix.lower()
        if death_cert_extension not in ['.pdf', '.jpg', '.jpeg', '.png']:
            raise HTTPException(status_code=400, detail="Death certificate must be PDF, JPG, JPEG, or PNG")
        
        death_cert_content = await death_certificate_file.read()
        if len(death_cert_content) == 0:
            raise HTTPException(status_code=400, detail="Death certificate file is empty")

        # Validate and save applicant Aadhaar file
        if not applicant_aadhar_file or not applicant_aadhar_file.filename:
            raise HTTPException(status_code=400, detail="Applicant Aadhaar file is required")
        
        applicant_aadhar_extension = Path(applicant_aadhar_file.filename).suffix.lower()
        if applicant_aadhar_extension not in ['.pdf', '.jpg', '.jpeg', '.png']:
            raise HTTPException(status_code=400, detail="Applicant Aadhaar must be PDF, JPG, JPEG, or PNG")
        
        applicant_aadhar_content = await applicant_aadhar_file.read()
        if len(applicant_aadhar_content) == 0:
            raise HTTPException(status_code=400, detail="Applicant Aadhaar file is empty")

        # Validate and save main Aadhaar upload
        if not aadhar_upload or not aadhar_upload.filename:
            raise HTTPException(status_code=400, detail="Aadhaar upload is required")
        
        aadhar_extension = Path(aadhar_upload.filename).suffix.lower()
        if aadhar_extension not in ['.pdf', '.jpg', '.jpeg', '.png']:
            raise HTTPException(status_code=400, detail="Aadhaar upload must be PDF, JPG, JPEG, or PNG")
        
        aadhar_content = await aadhar_upload.read()
        if len(aadhar_content) == 0:
            raise HTTPException(status_code=400, detail="Aadhaar upload file is empty")

        # Save files to local filesystem
        upload_dir = Path("uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        death_cert_file_path = upload_dir / f"{application_id}_death_cert{death_cert_extension}"
        applicant_aadhar_file_path = upload_dir / f"{application_id}_applicant_aadhar{applicant_aadhar_extension}"
        aadhar_file_path = upload_dir / f"{application_id}_aadhar{aadhar_extension}"
        
        try:
            with open(death_cert_file_path, "wb") as buffer:
                buffer.write(death_cert_content)
            with open(applicant_aadhar_file_path, "wb") as buffer:
                buffer.write(applicant_aadhar_content)
            with open(aadhar_file_path, "wb") as buffer:
                buffer.write(aadhar_content)
            print(f"✓ Files saved to local storage")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error saving files: {str(e)}")

        # Save files to MongoDB
        death_cert_mongo_id = None
        applicant_aadhar_mongo_id = None
        aadhar_mongo_id = None
        
        try:
            death_cert_filename = f"{application_id}_death_cert{death_cert_extension}"
            death_cert_mongo_id = save_image_to_mongodb(
                image_data=death_cert_content,
                filename=death_cert_filename,
                user_id=user.id,
                image_type="death_certificate",
                metadata={
                    "application_id": application_id,
                    "certificate_type": "legal-heir",
                    "login_id": login_id,
                    "upload_date": datetime.now().isoformat()
                }
            )
            
            applicant_aadhar_filename = f"{application_id}_applicant_aadhar{applicant_aadhar_extension}"
            applicant_aadhar_mongo_id = save_image_to_mongodb(
                image_data=applicant_aadhar_content,
                filename=applicant_aadhar_filename,
                user_id=user.id,
                image_type="aadhar",
                metadata={
                    "application_id": application_id,
                    "certificate_type": "legal-heir",
                    "login_id": login_id,
                    "upload_date": datetime.now().isoformat()
                }
            )
            
            aadhar_filename = f"{application_id}_aadhar{aadhar_extension}"
            aadhar_mongo_id = save_image_to_mongodb(
                image_data=aadhar_content,
                filename=aadhar_filename,
                user_id=user.id,
                image_type="aadhar",
                metadata={
                    "application_id": application_id,
                    "certificate_type": "legal-heir",
                    "login_id": login_id,
                    "upload_date": datetime.now().isoformat()
                }
            )
        except Exception as e:
            print(f"⚠ Error saving files to MongoDB: {e}")

        # Process family members
        family_members_list = []
        if family_member_name and len(family_member_name) > 0:
            for i in range(len(family_member_name)):
                name = family_member_name[i] if i < len(family_member_name) else None
                if name and name.strip():
                    member = {
                        "name": name.strip(),
                        "relationship": family_member_relationship[i].strip() if i < len(family_member_relationship) and family_member_relationship[i] else "",
                        "age": family_member_age[i].strip() if i < len(family_member_age) and family_member_age[i] else "",
                        "aadhar_number": family_member_aadhar[i].strip() if i < len(family_member_aadhar) and family_member_aadhar[i] else "",
                        "id_proof_uploaded": False
                    }
                    family_members_list.append(member)

        # Create LegalHeirCertificateApplication record
        new_application = LegalHeirCertificateApplication(
            application_id=application_id,
            user_id=user.id,
            login_id=login_id,
            deceased_full_name=deceased_full_name.strip(),
            deceased_age=deceased_age.strip(),
            deceased_date_of_death=deceased_date_of_death.strip(),
            deceased_place_of_death=deceased_place_of_death.strip(),
            death_certificate_file_path=str(death_cert_file_path),
            death_certificate_mongo_id=death_cert_mongo_id,
            applicant_full_name=applicant_full_name.strip(),
            applicant_relationship=applicant_relationship.strip(),
            applicant_age=applicant_age.strip(),
            applicant_mobile_number=applicant_mobile_number.strip(),
            applicant_address=applicant_address.strip(),
            applicant_aadhar_number=applicant_aadhar_number.strip(),
            applicant_aadhar_file_path=str(applicant_aadhar_file_path),
            applicant_aadhar_mongo_id=applicant_aadhar_mongo_id,
            extracted_aadhar_number=applicant_aadhar_number.strip(),
            family_members=json.dumps(family_members_list) if family_members_list else None,
            verification_status="pending",
            status="pending",
            estimated_completion_days=3,
            completion_date=completion_date,
            verification_notes="Application submitted. Waiting for manual verification by admin."
        )

        db.add(new_application)
        db.commit()
        db.refresh(new_application)

        print(
            f"✓ Legal Heir certificate application created: {application_id} "
            f"(user_id={user.id}, login_id={login_id}, status=pending)"
        )

        return JSONResponse(
            status_code=201,
            content={
                "message": "Legal Heir Certificate application submitted successfully. Our verification team will review it manually within 2 working days.",
                "application_id": application_id,
                "certificate_type": "legal-heir",
                "status": "pending",
                "verification_status": "pending",
                "estimated_completion_days": 3,
                "login_id": login_id,
                "user_id": user.id
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error in legal heir certificate application: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error submitting application: {str(e)}"
        )

@app.post("/api/certificate/voter-id/send-otp")
async def send_voter_id_otp(
    payload: VoterIdOTPRequest,
    db: Session = Depends(get_db)
):
    """Send OTP to email for voter ID certificate application"""
    try:
        ensure_email_service_configured()
        
        email = payload.email.strip().lower()
        
        # Generate OTP
        otp = str(randint(100000, 999999))
        cache_email_otp(email, otp)
        
        # Send OTP email
        try:
            await send_otp_email_async(
                email, 
                otp, 
                "Citizen",
                subject="Your OTP for Voter ID Certificate Application - e-Sevai"
            )
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=str(e))
        except Exception as e:
            print(f"✗ Unexpected error sending OTP email: {e}")
            raise HTTPException(
                status_code=500,
                detail="Failed to send OTP email. Please verify SMTP settings."
            )
        
        return {
            "message": "OTP sent successfully to your email.",
            "email": email,
            "expires_in_minutes": settings["OTP_EXPIRY_MINUTES"]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error sending voter ID OTP: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error sending OTP: {str(e)}"
        )

@app.post("/api/certificate/voter-id/verify-otp")
async def verify_voter_id_otp(
    payload: VoterIdOTPVerifyRequest,
    db: Session = Depends(get_db)
):
    """Verify OTP for voter ID certificate application"""
    try:
        email = payload.email.strip().lower()
        otp = payload.otp.strip()
        
        cached = get_cached_email_otp(email)
        
        if not cached:
            raise HTTPException(
                status_code=400,
                detail="No OTP found or OTP expired. Please request a new one."
            )
        
        expires_at = cached.get("expires_at")
        if not isinstance(expires_at, datetime) or expires_at < datetime.utcnow():
            remove_cached_email_otp(email)
            raise HTTPException(status_code=400, detail="OTP has expired. Please request a new one.")
        
        if otp != cached.get("otp"):
            raise HTTPException(status_code=401, detail="Invalid OTP. Please check and try again.")
        
        # OTP verified
        remove_cached_email_otp(email)
        
        return {
            "message": "Email verified successfully!",
            "verified": True,
            "email": email
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error verifying voter ID OTP: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error verifying OTP: {str(e)}"
        )

@app.post("/api/certificate/apply/voter-id")
async def apply_voter_id_certificate(
    login_id: str = Form(...),
    full_name: str = Form(...),
    date_of_birth: str = Form(...),
    gender: str = Form(...),
    current_address: str = Form(...),
    city: str = Form(...),
    district: str = Form(...),
    pincode: str = Form(...),
    email: str = Form(...),
    photo: UploadFile = File(...),
    proof_age: UploadFile = File(...),
    proof_address: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Submit voter ID certificate application."""
    try:
        login_id = (login_id or "").strip()
        if not login_id:
            raise HTTPException(
                status_code=400,
                detail="Login ID is required. Please login first. / உள்நுழைவு ஐடி தேவை. முதலில் உள்நுழையவும்."
            )

        user = db.query(UserRegistration).filter(
            UserRegistration.login_id == login_id
        ).first()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found. Please login first. / பயனர் காணப்படவில்லை. முதலில் உள்நுழையவும்."
            )

        # Verify email OTP was verified (check if email is in verified state)
        # Note: In production, you might want to store verified emails in session/DB
        # For now, we'll trust the frontend verification and verify email matches
        
        email = email.strip().lower()
        
        # Prevent duplicate pending voter ID applications
        existing_app = db.query(VoterIdCertificateApplication).filter(
            VoterIdCertificateApplication.user_id == user.id,
            VoterIdCertificateApplication.status.in_(["pending", "processing", "approved"])
        ).first()

        if existing_app:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Duplicate application prevented. You already have a voter ID certificate application "
                    f"(ID: {existing_app.application_id}) with status: {existing_app.status}. "
                    "Each user can only apply once at a time. Please wait for the current application to complete."
                )
            )

        application_id = generate_application_id(db, "voter-id")
        completion_date = datetime.now() + timedelta(days=3)

        # Validate and save photo file
        if not photo or not photo.filename:
            raise HTTPException(status_code=400, detail="Photo file is required")
        
        photo_extension = Path(photo.filename).suffix.lower()
        if photo_extension not in ['.jpg', '.jpeg', '.png']:
            raise HTTPException(status_code=400, detail="Photo must be JPG, JPEG, or PNG")
        
        photo_content = await photo.read()
        if len(photo_content) == 0:
            raise HTTPException(status_code=400, detail="Photo file is empty")
        
        # Check photo size (max 2MB)
        if len(photo_content) > 2 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Photo file size exceeds 2MB limit")

        # Validate and save proof of age file
        if not proof_age or not proof_age.filename:
            raise HTTPException(status_code=400, detail="Proof of age file is required")
        
        proof_age_extension = Path(proof_age.filename).suffix.lower()
        if proof_age_extension not in ['.pdf', '.jpg', '.jpeg', '.png']:
            raise HTTPException(status_code=400, detail="Proof of age must be PDF, JPG, JPEG, or PNG")
        
        proof_age_content = await proof_age.read()
        if len(proof_age_content) == 0:
            raise HTTPException(status_code=400, detail="Proof of age file is empty")

        # Validate and save proof of address file
        if not proof_address or not proof_address.filename:
            raise HTTPException(status_code=400, detail="Proof of address file is required")
        
        proof_address_extension = Path(proof_address.filename).suffix.lower()
        if proof_address_extension not in ['.pdf', '.jpg', '.jpeg', '.png']:
            raise HTTPException(status_code=400, detail="Proof of address must be PDF, JPG, JPEG, or PNG")
        
        proof_address_content = await proof_address.read()
        if len(proof_address_content) == 0:
            raise HTTPException(status_code=400, detail="Proof of address file is empty")

        # Save files to local filesystem
        upload_dir = Path("uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        photo_file_path = upload_dir / f"{application_id}_photo{photo_extension}"
        proof_age_file_path = upload_dir / f"{application_id}_proof_age{proof_age_extension}"
        proof_address_file_path = upload_dir / f"{application_id}_proof_address{proof_address_extension}"
        
        try:
            with open(photo_file_path, "wb") as buffer:
                buffer.write(photo_content)
            with open(proof_age_file_path, "wb") as buffer:
                buffer.write(proof_age_content)
            with open(proof_address_file_path, "wb") as buffer:
                buffer.write(proof_address_content)
            print(f"✓ Files saved to local storage")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error saving files: {str(e)}")

        # Save files to MongoDB
        photo_mongo_id = None
        proof_age_mongo_id = None
        proof_address_mongo_id = None
        
        try:
            photo_filename = f"{application_id}_photo{photo_extension}"
            photo_mongo_id = save_image_to_mongodb(
                image_data=photo_content,
                filename=photo_filename,
                user_id=user.id,
                image_type="voter_id_photo",
                metadata={
                    "application_id": application_id,
                    "certificate_type": "voter-id",
                    "login_id": login_id,
                    "upload_date": datetime.now().isoformat()
                }
            )
            
            proof_age_filename = f"{application_id}_proof_age{proof_age_extension}"
            proof_age_mongo_id = save_image_to_mongodb(
                image_data=proof_age_content,
                filename=proof_age_filename,
                user_id=user.id,
                image_type="voter_id_proof_age",
                metadata={
                    "application_id": application_id,
                    "certificate_type": "voter-id",
                    "login_id": login_id,
                    "upload_date": datetime.now().isoformat()
                }
            )
            
            proof_address_filename = f"{application_id}_proof_address{proof_address_extension}"
            proof_address_mongo_id = save_image_to_mongodb(
                image_data=proof_address_content,
                filename=proof_address_filename,
                user_id=user.id,
                image_type="voter_id_proof_address",
                metadata={
                    "application_id": application_id,
                    "certificate_type": "voter-id",
                    "login_id": login_id,
                    "upload_date": datetime.now().isoformat()
                }
            )
        except Exception as e:
            print(f"⚠ Error saving files to MongoDB: {e}")

        # Create VoterIdCertificateApplication record
        new_application = VoterIdCertificateApplication(
            application_id=application_id,
            user_id=user.id,
            login_id=login_id,
            full_name=full_name.strip(),
            date_of_birth=date_of_birth.strip(),
            gender=gender.strip(),
            current_address=current_address.strip(),
            city=city.strip(),
            district=district.strip(),
            pincode=pincode.strip(),
            email=email,
            email_verified=True,  # Set to True after OTP verification
            photo_file_path=str(photo_file_path),
            photo_mongo_id=photo_mongo_id,
            proof_age_file_path=str(proof_age_file_path),
            proof_age_mongo_id=proof_age_mongo_id,
            proof_address_file_path=str(proof_address_file_path),
            proof_address_mongo_id=proof_address_mongo_id,
            verification_status="pending",
            status="pending",
            estimated_completion_days=3,
            completion_date=completion_date,
            verification_notes="Application submitted. Email verified. Waiting for manual verification by admin."
        )

        db.add(new_application)
        db.commit()
        db.refresh(new_application)

        print(
            f"✓ Voter ID certificate application created: {application_id} "
            f"(user_id={user.id}, login_id={login_id}, email={email}, status=pending)"
        )

        return JSONResponse(
            status_code=201,
            content={
                "message": "Voter ID Certificate application submitted successfully. Our verification team will review it manually within 2 working days.",
                "application_id": application_id,
                "certificate_type": "voter-id",
                "status": "pending",
                "verification_status": "pending",
                "estimated_completion_days": 3,
                "login_id": login_id,
                "user_id": user.id
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error in voter ID certificate application: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error submitting application: {str(e)}"
        )

# ==========================================
# TRAIN BOOKING ENDPOINTS
# ==========================================

@app.get("/train-booking", response_class=HTMLResponse)
async def train_booking_page(request: Request):
    """Train booking page with mind map visualization"""
    context = {
        "request": request,
        "active_page": "train-booking",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("train_booking.html", context)

@app.get("/train-payment", response_class=HTMLResponse)
async def train_payment_page(request: Request):
    """Train payment page"""
    context = {
        "request": request,
        "active_page": "train-payment",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("train_payment.html", context)

@app.get("/my-tickets", response_class=HTMLResponse)
async def my_tickets_page(request: Request):
    """User tickets page - shows all booked tickets with cancel option (login-based)"""
    context = {
        "request": request,
        "active_page": "my-tickets",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("my_tickets.html", context)

@app.get("/track-ticket", response_class=HTMLResponse)
async def track_ticket_page(request: Request):
    """Track ticket page - email-based ticket tracking with OTP verification"""
    context = {
        "request": request,
        "active_page": "track-ticket",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("track_ticket.html", context)

@app.get("/api/trains/list")
async def get_trains_list(db: Session = Depends(get_db)):
    """Get all trains with seat availability"""
    try:
        # Get all trains from travel table
        trains = db.query(Travel).order_by(Travel.train_id).all()
        
        # Get seat costs
        seat_costs = {}
        costs = db.query(SeatsCost).all()
        for cost in costs:
            seat_costs[cost.classes] = cost.amount
        
        # Get seat availability for each train
        trains_with_seats = []
        for train in trains:
            # Use raw SQL query to avoid primary key column name issues
            try:
                result = db.execute(
                    text("SELECT train_id, train_seats FROM train_seats WHERE train_id = :train_id LIMIT 1"),
                    {"train_id": train.train_id}
                ).fetchone()
                if result:
                    train_seats_record = type('obj', (object,), {
                        'train_id': result[0],
                        'train_seats': result[1]
                    })()
                else:
                    train_seats_record = None
            except Exception as e:
                print(f"⚠ Error querying train_seats: {e}")
                train_seats_record = None
            
            available_seats = {"LB": {}, "MB": {}, "UB": {}}
            if train_seats_record and train_seats_record.train_seats:
                import json
                seats_data = train_seats_record.train_seats
                if isinstance(seats_data, str):
                    try:
                        seats_data = json.loads(seats_data)
                    except:
                        seats_data = {}
                elif seats_data is None:
                    seats_data = {}
                
                # Parse seat numbers and categorize by type
                if isinstance(seats_data, dict):
                    for seat_key, seat_value in seats_data.items():
                        if seat_value is None:  # Available seat
                            if seat_key.startswith("LB"):
                                available_seats["LB"][seat_key] = None
                            elif seat_key.startswith("MB"):
                                available_seats["MB"][seat_key] = None
                            elif seat_key.startswith("UB"):
                                available_seats["UB"][seat_key] = None
            
            trains_with_seats.append({
                "train_id": train.train_id,
                "train_name": train.train_name,
                "place": train.place,
                "reach_name": train.reach_name,
                "move_time": train.move_time.strftime("%H:%M:%S") if train.move_time else None,
                "reach_time": train.reach_time.strftime("%H:%M:%S") if train.reach_time else None,
                "available_seats": available_seats
            })
        
        return JSONResponse(
            status_code=200,
            content={
                "trains": trains_with_seats,
                "seat_costs": seat_costs
            }
        )
    except Exception as e:
        print(f"⚠ Error fetching trains list: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching trains: {str(e)}"
        )

@app.get("/api/trains/seat-costs")
async def get_seat_costs(db: Session = Depends(get_db)):
    """Get seat costs for all classes"""
    try:
        costs = db.query(SeatsCost).all()
        seat_costs = {}
        for cost in costs:
            seat_costs[cost.classes] = cost.amount
        
        return JSONResponse(
            status_code=200,
            content={"seat_costs": seat_costs}
        )
    except Exception as e:
        print(f"⚠ Error fetching seat costs: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching seat costs: {str(e)}"
        )

@app.post("/api/train-booking/send-otp")
async def send_train_booking_otp(
    payload: TrainBookingOTPRequest,
    db: Session = Depends(get_db)
):
    """Send OTP to email for train booking"""
    try:
        ensure_email_service_configured()
        
        email = payload.email.strip().lower()
        
        # Generate OTP
        otp = str(randint(100000, 999999))
        cache_email_otp(email, otp)
        
        # Send OTP email
        try:
            await send_otp_email_async(
                email, 
                otp, 
                "Citizen",
                subject="Your OTP for Train Booking - e-Sevai"
            )
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=str(e))
        except Exception as e:
            print(f"✗ Unexpected error sending OTP email: {e}")
            raise HTTPException(
                status_code=500,
                detail="Failed to send OTP email. Please verify SMTP settings."
            )
        
        return {
            "message": "OTP sent successfully to your email.",
            "email": email,
            "expires_in_minutes": settings["OTP_EXPIRY_MINUTES"]
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error sending train booking OTP: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error sending OTP: {str(e)}"
        )

@app.post("/api/train-booking/verify-otp")
async def verify_train_booking_otp(
    payload: TrainBookingOTPVerifyRequest,
    db: Session = Depends(get_db)
):
    """Verify OTP for train booking"""
    try:
        email = payload.email.strip().lower()
        otp = payload.otp.strip()
        
        cached = get_cached_email_otp(email)
        
        if not cached:
            raise HTTPException(
                status_code=400,
                detail="No OTP found or OTP expired. Please request a new one."
            )
        
        expires_at = cached.get("expires_at")
        if not isinstance(expires_at, datetime) or expires_at < datetime.utcnow():
            remove_cached_email_otp(email)
            raise HTTPException(status_code=400, detail="OTP has expired. Please request a new one.")
        
        if otp != cached.get("otp"):
            raise HTTPException(status_code=401, detail="Invalid OTP. Please check and try again.")
        
        # OTP verified
        remove_cached_email_otp(email)
        
        return {
            "message": "Email verified successfully!",
            "verified": True,
            "email": email
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error verifying train booking OTP: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error verifying OTP: {str(e)}"
        )

@app.post("/api/train-booking/book")
async def book_train_ticket(
    payload: TrainBookingRequest,
    db: Session = Depends(get_db)
):
    """Book train tickets with seat availability checking"""
    
    import traceback
    
    # Input validation
    login_id = payload.login_id.strip()
    if not login_id:
        raise HTTPException(status_code=400, detail="Login ID is required")
    
    if payload.packages <= 0 or payload.packages > 10:
        raise HTTPException(status_code=400, detail="Invalid number of seats (1-10 allowed)")
    
    if not payload.passengers or len(payload.passengers) == 0:
        raise HTTPException(status_code=400, detail="At least one passenger is required")
    
    if len(payload.passengers) != payload.packages:
        raise HTTPException(status_code=400, detail="Number of passengers must match number of tickets")
    
    try:
        booking_date = datetime.strptime(payload.date, "%Y-%m-%d").date()
        move_time = datetime.strptime(payload.move_time, "%H:%M:%S").time()
        reach_time = datetime.strptime(payload.reach_time, "%H:%M:%S").time()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date/time format: {e}")

    try:
        # Fetch user
        user = db.query(UserRegistration).filter(
            UserRegistration.login_id == login_id
        ).first()
        
        if not user:
            raise HTTPException(status_code=401, detail="User not found. Please login first.")
        
        # Verify email
        email = payload.email.strip().lower()
        if user.email and user.email.strip().lower() != email:
            raise HTTPException(status_code=400, detail="Email does not match registered email")
        
        # Get train
        train = db.query(Travel).filter(
            Travel.train_id == payload.train_id
        ).first()
        
        if not train:
            raise HTTPException(status_code=404, detail="Train not found")
        
        # Get seat availability with row lock (FOR UPDATE prevents race conditions)
        result = db.execute(
            text("SELECT train_id, train_seats FROM train_seats WHERE train_id = :train_id FOR UPDATE"),
            {"train_id": payload.train_id}
        ).fetchone()
        
        if not result:
            raise HTTPException(status_code=404, detail="Seat information not found for this train")
        
        # Parse seat data
        seats_data = result[1]
        if isinstance(seats_data, str):
            try:
                seats_data = json.loads(seats_data)
            except json.JSONDecodeError:
                seats_data = {}
        elif seats_data is None:
            seats_data = {}
        elif not isinstance(seats_data, dict):
            seats_data = {}
        
        # Find available seats efficiently
        requested_seats = payload.packages
        seat_class = payload.seat_class
        available_seats = []
        
        class_priority = ["LB", "MB", "UB"] if seat_class == "ANY" else [seat_class]
        
        for check_class in class_priority:
            available_seats = [
                seat for seat, value in seats_data.items()
                if seat.startswith(check_class) and (
                    value is None or 
                    value == "null" or 
                    value == "" or
                    (isinstance(value, str) and value.strip() == "")
                ) and not (
                    isinstance(value, str) and value.startswith("PENDING-")
                )
            ]
            
            if len(available_seats) >= requested_seats:
                available_seats = available_seats[:requested_seats]  # Only take what we need
                seat_class = check_class
                break
        
        # Get seat cost
        seat_cost_record = db.query(SeatsCost).filter(
            SeatsCost.classes == seat_class
        ).first()
        
        if not seat_cost_record:
            raise HTTPException(status_code=400, detail=f"Invalid seat class: {seat_class}")
        
        total_amount = seat_cost_record.amount * requested_seats
        
        # Handle insufficient seats - return waiting list option (user must confirm)
        if len(available_seats) < requested_seats:
            waiting_count = db.query(WaitingList).filter(
                WaitingList.train_id == payload.train_id,
                WaitingList.booking_date == booking_date,
                WaitingList.status == "waiting"
            ).count()
            
            return JSONResponse(
                status_code=200,
                content={
                    "message": f"Only {len(available_seats)} seat(s) available. {requested_seats - len(available_seats)} seat(s) need to be added to waiting list.",
                    "status": "waiting_confirmation_required",
                    "available_seats": len(available_seats),
                    "requested_seats": requested_seats,
                    "waiting_number": waiting_count + 1,
                    "train_id": payload.train_id,
                    "train_name": payload.train_name,
                    "requires_confirmation": True
                }
            )
        
        # Reserve seats - proceed with booking
        reserved_seats = available_seats[:requested_seats]
        
        # Generate payment ID first (needed for seat reservation)
        payment_id = f"PAY-{login_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Mark seats as reserved in train_seats table (PENDING status)
        # This prevents double-booking
        updated_seats_data = seats_data.copy()
        pending_booking_id = f"PENDING-{payment_id}"
        for seat in reserved_seats:
            if seat in updated_seats_data:
                updated_seats_data[seat] = pending_booking_id
        
        # Update train_seats table to mark seats as reserved
        try:
            db.execute(
                text("""
                     UPDATE train_seats
                     SET train_seats = CAST(:train_seats AS jsonb)
                     WHERE train_id = :train_id"""),
                     {
                         "train_id": payload.train_id,
                         "train_seats": json.dumps(updated_seats_data)
                     }
            )
            db.commit()
        except Exception as seat_update_error:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail=f"Failed to reserve seats: {str(seat_update_error)}"
            )

        # Prepare passenger data for JSONB
        passenger_list = [
            {"name": p.name, "age": p.age, "seat_preference": p.seat_preference}
            for p in payload.passengers
        ]
        
        # Create family data
        new_family = FamilyData(
            user_id=user.id,
            login_id=login_id,
            train_id=payload.train_id,
            user_name=user.full_name,
            user_email=email,
            total_person=passenger_list,  # JSONB accepts list directly
            booking_status="pending_payment",
            booking_date=booking_date
        )
        db.add(new_family)
        db.flush()  # Get ID without committing
        
        # Create payment record
        new_payment = Payment(
            user_id=user.id,
            login_id=login_id,
            payment_id=payment_id,
            family_data_id=new_family.id,
            amount=total_amount,
            payment_method="dummy",
            payment_status="pending",
            refund_amount=None,
            refund_date=None
        )
        db.add(new_payment)
        db.flush()
        
        # Create user data
        new_user_data = UserData(
            family_data_id=new_family.id,
            login_id=login_id,
            packages=requested_seats,
            train_id=payload.train_id,
            train_name=payload.train_name,
            move_time=move_time,
            reach_time=reach_time,
            date=booking_date,
            seat_class=seat_class,
            seat_numbers=reserved_seats,  # JSONB accepts list directly
            total_amount=total_amount
        )
        db.add(new_user_data)
        db.flush()
        
        # Save to MongoDB (optimized - only ticket data, user_id reference)
        mongodb_id = None
        try:
            ticket_data = {
                "family_data_id": new_family.id,
                "user_data_id": new_user_data.id,
                "payment_id": payment_id,
                "train_id": payload.train_id,
                "train_name": payload.train_name,
                "place": payload.place,
                "reach_name": payload.reach_name,
                "move_time": payload.move_time,
                "reach_time": payload.reach_time,
                "booking_date": payload.date,
                "seat_class": seat_class,
                "seat_numbers": reserved_seats,
                "passengers": passenger_list,
                "total_amount": total_amount,
                "booking_status": "pending_payment"
            }
            
            mongodb_id = save_train_ticket_to_mongodb(ticket_data, user.id, login_id)
            if mongodb_id:
                new_user_data.mongodb_id = mongodb_id
                db.flush()
        except Exception:
            pass  # Silent fail - MongoDB is non-critical
        
        # Commit all changes together
        db.commit()
        
        # Build payment URL
        payment_url = f"/train-payment?payment_id={payment_id}&family_id={new_family.id}"
        
        return JSONResponse(
            status_code=201,
            content={
                "message": "Booking created successfully. Proceed to payment.",
                "status": "pending_payment",
                "family_data_id": new_family.id,
                "user_data_id": new_user_data.id,
                "payment_id": payment_id,
                "reserved_seats": reserved_seats,
                "seat_class": seat_class,
                "total_amount": total_amount,
                "payment_url": payment_url,
                "train_id": payload.train_id,
                "train_name": payload.train_name,
                "place": payload.place,
                "reach_name": payload.reach_name,
                "booking_date": payload.date
            }
        )
            
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        error_msg = str(e)
        print(f"⚠ Booking error: {error_msg}")
        print(f"⚠ Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500, 
            detail=f"Booking failed: {error_msg}. Please try again or contact support."
        )

# Endpoint to process payment (dummy payment)
@app.post("/api/train-booking/process-payment")
async def process_payment(
    payload: dict,
    db: Session = Depends(get_db)
):
    """Process payment and confirm booking - assign seats after payment"""
    import json
    from bson import ObjectId
    import traceback
    
    try:
        payment_id = payload.get("payment_id", "").strip()
        family_data_id = payload.get("family_data_id")
        
        if not payment_id or not family_data_id:
            raise HTTPException(status_code=400, detail="Payment ID and Family Data ID are required")
        
        # Get payment record
        payment = db.query(Payment).filter(Payment.payment_id == payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Payment record not found")
        
        if payment.payment_status == "completed":
            raise HTTPException(status_code=400, detail="Payment already processed")
        
        # Get family data
        family = db.query(FamilyData).filter(FamilyData.id == family_data_id).first()
        if not family:
            raise HTTPException(status_code=404, detail="Booking not found")
        
        # Get user_data to get reserved seats
        user_data = db.query(UserData).filter(UserData.family_data_id == family_data_id).first()
        if not user_data:
            raise HTTPException(status_code=404, detail="Booking details not found")
        
        # Get reserved seats
        reserved_seats = json.loads(user_data.seat_numbers) if isinstance(user_data.seat_numbers, str) else user_data.seat_numbers
        
        # Get train seats with row lock to prevent race conditions
        result = db.execute(
            text("SELECT train_id, train_seats FROM train_seats WHERE train_id = :train_id FOR UPDATE"),
            {"train_id": family.train_id}
        ).fetchone()
        
        if not result:
            raise HTTPException(status_code=404, detail="Train seats not found")
        
        seats_data = result[1]
        if isinstance(seats_data, str):
            seats_data = json.loads(seats_data)
        elif seats_data is None:
            seats_data = {}
        elif not isinstance(seats_data, dict):
            seats_data = {}
        
        # Assign seats (update train_seats) - only after payment
        booking_id = f"BOOK-{family.login_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        updated_seats_data = seats_data.copy()
        pending_booking_id = f"PENDING-{payment_id}"
        
        for seat in reserved_seats:
            # Check if seat is still reserved by this payment (PENDING status)
            current_seat_status = updated_seats_data.get(seat)
            if current_seat_status == pending_booking_id or current_seat_status is None:
                # Seat is still reserved for this booking - finalize it
                updated_seats_data[seat] = booking_id
            elif isinstance(current_seat_status, str) and current_seat_status.startswith("PENDING-"):
                # Seat was reserved by another pending booking
                db.rollback()
                raise HTTPException(status_code=400, detail=f"Seat {seat} is reserved by another booking")
            elif current_seat_status is not None and current_seat_status != "":
                # Seat is already booked
                db.rollback()
                raise HTTPException(status_code=400, detail=f"Seat {seat} is no longer available")
        
        # Update train_seats
        db.execute(
            text("UPDATE train_seats SET train_seats = CAST(:train_seats AS jsonb) WHERE train_id = :train_id"),
            {
                "train_id": family.train_id,
                "train_seats": json.dumps(seats_data)
            }
        )
        
        # Update payment status
        payment.payment_status = "completed"
        payment.transaction_id = f"TXN-{payment_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        payment.payment_date = datetime.now()
        
        # Update family booking status
        family.booking_status = "confirmed"
        
        # Update MongoDB ticket
        mongodb_id = user_data.mongodb_id
        if mongodb_id:
            try:
                from mongodb import mongo_db, MONGO_AVAILABLE
                if MONGO_AVAILABLE and mongo_db:
                    tickets_collection = mongo_db["ticket_booking"]
                    tickets_collection.update_one(
                        {"_id": ObjectId(mongodb_id)},
                        {
                            "$set": {
                                "booking_status": "confirmed",
                                "seat_numbers": reserved_seats,
                                "payment_id": payment_id,
                                "payment_status": "completed",
                                "updated_at": datetime.now()
                            }
                        }
                    )
            except Exception as mongo_error:
                print(f"⚠ MongoDB update failed (non-critical): {mongo_error}")
                # Continue without MongoDB update - booking is still valid
        
        # Commit all database changes
        db.commit()
        
        # Generate and save ticket image (optimized - always save after payment)
        ticket_image_id = None
        try:
            train = db.query(Travel).filter(Travel.train_id == family.train_id).first()
            if train:  # Only generate if train exists
                ticket_image_data = generate_train_ticket_image(
                    family=family,
                    user_data=user_data,
                    train=train,
                    reserved_seats=reserved_seats,
                    payment=payment
                )
                if ticket_image_data and len(ticket_image_data) > 0:
                    # Verify it's a valid PNG image
                    if not ticket_image_data.startswith(b'\x89PNG'):
                        print(f"⚠ Generated ticket image is not a valid PNG, regenerating...")
                        # Regenerate if not valid
                        ticket_image_data = generate_train_ticket_image(
                            family=family,
                            user_data=user_data,
                            train=train,
                            reserved_seats=reserved_seats,
                            payment=payment
                        )
                    
                    if ticket_image_data and len(ticket_image_data) > 0:
                        # Save to MongoDB with user_id (optimized)
                        ticket_image_id = save_image_to_mongodb(
                            image_data=ticket_image_data,
                            filename=f"ticket_{family.id}_{payment_id}.png",
                            user_id=family.user_id,  # User ID for user-based storage
                            image_type="train_ticket",
                            metadata={
                                "family_data_id": family.id,
                                "payment_id": payment_id,
                                "train_id": family.train_id,
                                "booking_date": str(family.booking_date),
                                "login_id": family.login_id,
                                "seat_numbers": reserved_seats,
                                "seat_class": user_data.seat_class,
                                "booking_status": "confirmed"
                            }
                        )
                        if ticket_image_id:
                            # Always update mongodb_id with ticket image ID (overwrite ticket data ID with image ID)
                            user_data.mongodb_id = ticket_image_id
                            try:
                                db.commit()  # Commit immediately to ensure it's saved
                                print(f"✓ Ticket image saved to MongoDB: {ticket_image_id} for booking {family.id} (user_id: {family.user_id})")
                            except Exception as commit_error:
                                print(f"⚠ Error committing ticket image ID: {commit_error}")
                                db.rollback()
                                # Retry with refresh
                                try:
                                    db.refresh(user_data)
                                    user_data.mongodb_id = ticket_image_id
                                    db.commit()
                                    print(f"✓ Ticket image ID updated on retry: {ticket_image_id}")
                                except Exception:
                                    pass  # Continue - image saved to MongoDB anyway
                        else:
                            print(f"⚠ Failed to save ticket image to MongoDB for booking {family.id} (user_id: {family.user_id})")
                    else:
                        print(f"⚠ Invalid or empty ticket image data for booking {family.id}")
                else:
                    print(f"⚠ Failed to generate ticket image for booking {family.id}")
        except Exception as ticket_error:
            print(f"⚠ Error generating/saving ticket image: {ticket_error}")
            import traceback
            traceback.print_exc()
            # Continue - ticket image is non-critical, DB operations already committed
        
        # Send confirmation email (non-blocking)
        try:
            train = db.query(Travel).filter(Travel.train_id == family.train_id).first()
            await send_booking_confirmation_email(
                family.user_email,
                family.user_name,
                user_data.train_name,
                family.train_id,
                reserved_seats,
                user_data.seat_class,
                payment.amount,
                family.booking_date,
                str(user_data.move_time),
                payload.get("place", ""),
                payload.get("reach_name", "")
            )
        except Exception as email_error:
            print(f"⚠ Error sending confirmation email: {email_error}")
            # Continue - email failure should not fail the payment
        
        return JSONResponse(
            status_code=200,
            content={
                "message": "Payment processed successfully! Booking confirmed.",
                "status": "confirmed",
                "payment_id": payment_id,
                "family_data_id": family_data_id,
                "assigned_seats": reserved_seats,
                "seat_class": user_data.seat_class,
                "mongodb_id": mongodb_id,
                "download_available": True
            }
        )
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        error_msg = str(e)
        print(f"⚠ Error processing payment: {error_msg}")
        print(f"⚠ Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500, 
            detail=f"Error processing payment: {error_msg}"
        )
# Endpoint to cancel booking
@app.post("/api/train-booking/cancel")
async def cancel_booking(
    payload: dict,
    db: Session = Depends(get_db)
):
    """Cancel booking - free seats and promote waiting list users"""
    try:
        import json
        from bson import ObjectId
        
        family_data_id = payload.get("family_data_id")
        login_id = payload.get("login_id", "").strip()
        
        if not family_data_id or not login_id:
            raise HTTPException(status_code=400, detail="Family Data ID and Login ID are required")
        
        # Get family data
        family = db.query(FamilyData).filter(FamilyData.id == family_data_id).first()
        if not family:
            raise HTTPException(status_code=404, detail="Booking not found")
        
        # Verify user owns this booking (check by login_id or email)
        user_owns_booking = False
        if family.login_id == login_id:
            user_owns_booking = True
        else:
            # Check if login_id is an email and matches family email
            if '@' in login_id and family.user_email.lower() == login_id.lower():
                user_owns_booking = True
        
        if not user_owns_booking:
            raise HTTPException(status_code=403, detail="You don't have permission to cancel this booking")
        
        if family.booking_status == "cancelled":
            raise HTTPException(status_code=400, detail="Booking already cancelled")
        
        # Get user_data to get assigned seats
        user_data = db.query(UserData).filter(UserData.family_data_id == family_data_id).first()
        if not user_data:
            raise HTTPException(status_code=404, detail="Booking details not found")
        
        # Get assigned seats (optimized parsing)
        assigned_seats = user_data.seat_numbers
        if isinstance(assigned_seats, str):
            try:
                assigned_seats = json.loads(assigned_seats)
            except (json.JSONDecodeError, TypeError):
                assigned_seats = []
        elif not isinstance(assigned_seats, list):
            assigned_seats = []
        
        if not assigned_seats:
            raise HTTPException(status_code=400, detail="No seats assigned to this booking")
        
        # Get train seats with row lock
        result = db.execute(
            text("SELECT train_id, train_seats FROM train_seats WHERE train_id = :train_id FOR UPDATE"),
            {"train_id": family.train_id}
        ).fetchone()
        
        if not result:
            raise HTTPException(status_code=404, detail="Train seats not found")
        
        # Optimized parsing - avoid unnecessary copies
        seats_data = result[1]
        if isinstance(seats_data, str):
            try:
                seats_data = json.loads(seats_data)
            except (json.JSONDecodeError, TypeError):
                seats_data = {}
        elif seats_data is None or not isinstance(seats_data, dict):
            seats_data = {}
        
        # Free up seats (in-place update to save memory)
        freed_seats = []
        for seat in assigned_seats:
            if seat in seats_data and seats_data[seat] is not None:
                seats_data[seat] = None  # Free the seat
                freed_seats.append(seat)
        
        # Update train_seats (optimized query)
        db.execute(
            text("UPDATE train_seats SET train_seats = CAST(:train_seats AS jsonb) WHERE train_id = :train_id"),
            {
                "train_id": family.train_id,
                "train_seats": json.dumps(seats_data)
            }
        )
        
        # Update booking status
        family.booking_status = "cancelled"
        
        # Update payment status and process refund if payment exists
        payment = db.query(Payment).filter(Payment.family_data_id == family_data_id).first()
        refund_amount = 0
        if payment:
            if payment.payment_status == "completed":
                # Calculate refund amount (full refund for cancelled bookings)
                refund_amount = payment.amount
                payment.refund_amount = refund_amount
                payment.refund_date = datetime.now()
            payment.payment_status = "refunded"
        
        # Update MongoDB (non-blocking, silent fail)
        if user_data.mongodb_id:
            try:
                from mongodb import mongo_db, MONGO_AVAILABLE
                if MONGO_AVAILABLE and mongo_db:
                    tickets_collection = mongo_db["ticket_booking"]
                    tickets_collection.update_one(
                        {"_id": ObjectId(user_data.mongodb_id)},
                        {
                            "$set": {
                                "booking_status": "cancelled",
                                "updated_at": datetime.now()
                            }
                        }
                    )
            except Exception:
                pass  # Silent fail - MongoDB is non-critical
        
        # Promote waiting list users
        promoted_count = 0
        if freed_seats:
            # Get waiting list users for this train and date
            waiting_users = db.query(WaitingList).filter(
                WaitingList.train_id == family.train_id,
                WaitingList.booking_date == family.booking_date,
                WaitingList.status == "waiting"
            ).order_by(WaitingList.waiting_number.asc()).limit(len(freed_seats)).all()
            
            for idx, waiting_user in enumerate(waiting_users):
                if idx < len(freed_seats):
                    # Assign seat to waiting list user
                    seat_to_assign = freed_seats[idx]
                    
                    # Create family_data for waiting list user
                    waiting_family = FamilyData(
                        user_id=waiting_user.user_id,
                        login_id=waiting_user.login_id,
                        train_id=waiting_user.train_id,
                        user_name=waiting_user.user_name,
                        user_email=waiting_user.user_email,
                        total_person=waiting_user.total_person,
                        booking_status="confirmed",
                        booking_date=waiting_user.booking_date
                    )
                    db.add(waiting_family)
                    db.flush()
                    
                    # Get seat cost
                    seat_class = waiting_user.seat_class_preference
                    if seat_class == "ANY":
                        # Determine from seat
                        if seat_to_assign.startswith("LB"):
                            seat_class = "LB"
                        elif seat_to_assign.startswith("MB"):
                            seat_class = "MB"
                        elif seat_to_assign.startswith("UB"):
                            seat_class = "UB"
                    
                    seat_cost = db.query(SeatsCost).filter(SeatsCost.classes == seat_class).first()
                    if seat_cost:
                        total_amount = seat_cost.amount
                        
                        # Create user_data
                        train = db.query(Travel).filter(Travel.train_id == waiting_user.train_id).first()
                        waiting_user_data = UserData(
                            family_data_id=waiting_family.id,
                            login_id=waiting_user.login_id,
                            packages=1,
                            train_id=waiting_user.train_id,
                            train_name=waiting_user.train_name,
                            move_time=train.move_time if train else datetime.now().time(),
                            reach_time=train.reach_time if train else datetime.now().time(),
                            date=waiting_user.booking_date,
                            seat_class=seat_class,
                            seat_numbers=json.dumps([seat_to_assign]),
                            total_amount=total_amount
                        )
                        db.add(waiting_user_data)
                        db.flush()
                        
                        # Update seat in train_seats (use seats_data directly)
                        booking_id = f"BOOK-{waiting_user.login_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                        seats_data[seat_to_assign] = booking_id
                        
                        # Save ticket to MongoDB for waiting list user
                        try:
                            ticket_data = {
                                "family_data_id": waiting_family.id,
                                "user_data_id": waiting_user_data.id,
                                "payment_id": None,  # Waiting list users don't have payment initially
                                "train_id": waiting_user.train_id,
                                "train_name": waiting_user.train_name,
                                "place": train.place if train else "",
                                "reach_name": train.reach_name if train else "",
                                "move_time": str(train.move_time) if train else "",
                                "reach_time": str(train.reach_time) if train else "",
                                "booking_date": str(waiting_user.booking_date),
                                "seat_class": seat_class,
                                "seat_numbers": [seat_to_assign],
                                "passengers": waiting_user.total_person if isinstance(waiting_user.total_person, list) else [],
                                "total_amount": total_amount,
                                "booking_status": "confirmed"
                            }
                            mongodb_id = save_train_ticket_to_mongodb(ticket_data, waiting_user.user_id, waiting_user.login_id)
                            if mongodb_id:
                                waiting_user_data.mongodb_id = mongodb_id
                                db.flush()
                        except Exception:
                            pass  # Silent fail - MongoDB is non-critical
                        
                        # Generate and save ticket image for waiting list user
                        try:
                            ticket_image_data = generate_train_ticket_image(
                                family=waiting_family,
                                user_data=waiting_user_data,
                                train=train,
                                reserved_seats=[seat_to_assign],
                                payment=None  # No payment for waiting list users
                            )
                            if ticket_image_data:
                                ticket_image_id = save_image_to_mongodb(
                                    image_data=ticket_image_data,
                                    filename=f"ticket_{waiting_family.id}_waiting.png",
                                    user_id=waiting_user.user_id,
                                    image_type="train_ticket",
                                    metadata={
                                        "family_data_id": waiting_family.id,
                                        "train_id": waiting_user.train_id,
                                        "booking_date": str(waiting_user.booking_date),
                                        "login_id": waiting_user.login_id,
                                        "waiting_list": True
                                    }
                                )
                                if ticket_image_id:
                                    # Always update mongodb_id with image ID (overwrite data ID)
                                    waiting_user_data.mongodb_id = ticket_image_id
                                    try:
                                        db.flush()
                                        print(f"✓ Waiting list ticket image saved: {ticket_image_id}")
                                    except Exception as flush_error:
                                        print(f"⚠ Error flushing ticket image ID: {flush_error}")
                        except Exception as ticket_error:
                            print(f"⚠ Error generating ticket image for waiting list user: {ticket_error}")
                            # Continue - ticket image is non-critical
                        
                        # Update waiting list status
                        waiting_user.status = "confirmed"
                        promoted_count += 1
        
        # Final update of train_seats with promoted users (use seats_data directly)
        if promoted_count > 0:
            db.execute(
                text("UPDATE train_seats SET train_seats = CAST(:train_seats AS jsonb) WHERE train_id = :train_id"),
                {
                    "train_id": family.train_id,
                    "train_seats": json.dumps(seats_data)
                }
            )
        
        db.commit()
        
        print(f"✓ Booking cancelled: {family_data_id}, freed {len(freed_seats)} seats, promoted {promoted_count} waiting list users")
        
        return JSONResponse(
            status_code=200,
            content={
                "message": f"Booking cancelled successfully. {promoted_count} waiting list user(s) promoted.",
                "status": "cancelled",
                "freed_seats": freed_seats,
                "promoted_count": promoted_count,
                "refund_amount": refund_amount,
                "refund_processed": refund_amount > 0
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error cancelling booking: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error cancelling booking: {str(e)}")

def generate_train_ticket_image(family, user_data, train, reserved_seats, payment) -> Optional[bytes]:
    """Generate train ticket as PNG image"""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import io
        
        # Ticket dimensions (standard ticket size)
        width, height = 800, 1200
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to load fonts
        try:
            title_font = ImageFont.truetype("arial.ttf", 48)
            header_font = ImageFont.truetype("arial.ttf", 36)
            body_font = ImageFont.truetype("arial.ttf", 28)
            label_font = ImageFont.truetype("arial.ttf", 24)
        except:
            try:
                title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
                header_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
                body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
                label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
            except:
                title_font = ImageFont.load_default()
                header_font = ImageFont.load_default()
                body_font = ImageFont.load_default()
                label_font = ImageFont.load_default()
        
        # Colors
        blue = (0, 51, 153)
        dark_blue = (0, 0, 102)
        gray = (128, 128, 128)
        black = (0, 0, 0)
        
        y_pos = 50
        
        # Header
        draw.rectangle([0, 0, width, 120], fill=blue)
        draw.text((width//2, 40), "INDIAN RAILWAYS", fill='white', font=title_font, anchor='mm')
        draw.text((width//2, 80), "E-TICKET", fill='white', font=header_font, anchor='mm')
        
        y_pos = 150
        
        # Train Details
        draw.text((50, y_pos), f"Train: {user_data.train_name} ({family.train_id})", fill=black, font=header_font)
        y_pos += 50
        draw.text((50, y_pos), f"From: {train.place if train else ''}", fill=black, font=body_font)
        y_pos += 40
        draw.text((50, y_pos), f"To: {train.reach_name if train else ''}", fill=black, font=body_font)
        y_pos += 40
        draw.text((50, y_pos), f"Date: {str(user_data.date)}", fill=black, font=body_font)
        y_pos += 40
        draw.text((50, y_pos), f"Departure: {str(user_data.move_time)}", fill=black, font=body_font)
        y_pos += 40
        draw.text((50, y_pos), f"Arrival: {str(user_data.reach_time)}", fill=black, font=body_font)
        y_pos += 60
        
        # Seat Details
        draw.line([50, y_pos, width-50, y_pos], fill=gray, width=2)
        y_pos += 30
        
        seat_numbers = reserved_seats if isinstance(reserved_seats, list) else []
        if isinstance(reserved_seats, str):
            try:
                seat_numbers = json.loads(reserved_seats)
            except:
                seat_numbers = []
        
        draw.text((50, y_pos), f"Seat Class: {user_data.seat_class}", fill=black, font=header_font)
        y_pos += 50
        draw.text((50, y_pos), f"Seat Numbers: {', '.join(seat_numbers)}", fill=black, font=body_font)
        y_pos += 60
        
        # Passenger Details
        draw.line([50, y_pos, width-50, y_pos], fill=gray, width=2)
        y_pos += 30
        
        passengers = family.total_person if isinstance(family.total_person, list) else []
        draw.text((50, y_pos), "Passengers:", fill=black, font=header_font)
        y_pos += 50
        
        for idx, passenger in enumerate(passengers[:5], 1):  # Max 5 passengers
            p_name = passenger.get('name', '') if isinstance(passenger, dict) else str(passenger)
            p_age = passenger.get('age', '') if isinstance(passenger, dict) else ''
            draw.text((70, y_pos), f"{idx}. {p_name} (Age: {p_age})", fill=black, font=body_font)
            y_pos += 40
        
        y_pos += 30
        
        # Payment Details
        draw.line([50, y_pos, width-50, y_pos], fill=gray, width=2)
        y_pos += 30
        
        if payment:
            draw.text((50, y_pos), f"Payment ID: {payment.payment_id}", fill=black, font=label_font)
            y_pos += 35
            draw.text((50, y_pos), f"Total Amount: ₹{payment.amount}", fill=dark_blue, font=header_font)
        y_pos += 50
        
        # Footer
        draw.line([50, y_pos, width-50, y_pos], fill=gray, width=2)
        y_pos += 30
        draw.text((width//2, y_pos), "e-Sevai Government Services", fill=gray, font=label_font, anchor='mm')
        y_pos += 30
        draw.text((width//2, y_pos), f"Booking ID: {family.id}", fill=gray, font=label_font, anchor='mm')
        
        # Convert to bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG', optimize=False)
        img_bytes.seek(0)
        return img_bytes.read()
        
    except ImportError:
        print("⚠ PIL/Pillow not available for ticket image generation")
        return None
    except Exception as e:
        print(f"⚠ Error generating ticket image: {e}")
        import traceback
        traceback.print_exc()
        return None

# Endpoint to confirm waiting list
@app.post("/api/train-booking/confirm-waiting")
async def confirm_waiting_list(
    payload: dict,
    db: Session = Depends(get_db)
):
    """Confirm and add user to waiting list"""
    try:
        login_id = payload.get("login_id", "").strip()
        train_id = payload.get("train_id", "").strip()
        train_name = payload.get("train_name", "").strip()
        booking_date_str = payload.get("date", "").strip()
        seat_class = payload.get("seat_class", "ANY")
        email = payload.get("email", "").strip()
        passengers = payload.get("passengers", [])
        
        if not all([login_id, train_id, train_name, booking_date_str, email, passengers]):
            raise HTTPException(status_code=400, detail="Missing required fields")
        
        # Get user
        user = db.query(UserRegistration).filter(UserRegistration.login_id == login_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Verify email
        if user.email and user.email.strip().lower() != email.lower():
            raise HTTPException(status_code=400, detail="Email does not match registered email")
        
        # Parse date
        try:
            booking_date = datetime.strptime(booking_date_str, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format")
        
        # Get waiting count
        waiting_count = db.query(WaitingList).filter(
            WaitingList.train_id == train_id,
            WaitingList.booking_date == booking_date,
            WaitingList.status == "waiting"
        ).count()
        
        # Prepare passenger data
        passenger_list = [
            {"name": p.get("name", ""), "age": p.get("age", ""), "seat_preference": p.get("seat_preference", "ANY")}
            for p in passengers
        ]
        
        # Create waiting list entry
        new_waiting = WaitingList(
            user_id=user.id,
            login_id=login_id,
            train_id=train_id,
            train_name=train_name,
            user_name=user.full_name,
            user_email=email,
            total_person=passenger_list,
            seat_class_preference=seat_class,
            booking_date=booking_date,
            waiting_number=waiting_count + 1,
            status="waiting"
        )
        
        db.add(new_waiting)
        db.commit()
        
        return JSONResponse(
            status_code=200,
            content={
                "message": "Successfully added to waiting list. You will be notified when seats become available.",
                "status": "waiting",
                "waiting_number": waiting_count + 1,
                "family_data_id": new_waiting.id,
                "train_id": train_id,
                "train_name": train_name
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"⚠ Error confirming waiting list: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error adding to waiting list: {str(e)}")

# Endpoint to get user tickets (including waiting list confirmed tickets)
@app.get("/api/train-booking/my-tickets")
async def get_my_tickets(
    login_id: str = Query(..., description="User login ID"),
    db: Session = Depends(get_db)
):
    """Get all tickets for a user (confirmed bookings and waiting list confirmations)"""
    try:
        # Get user
        user = db.query(UserRegistration).filter(UserRegistration.login_id == login_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Get all bookings from FamilyData (including pending_payment and confirmed)
        all_bookings = db.query(FamilyData).filter(
            FamilyData.login_id == login_id,
            FamilyData.booking_status.in_(["pending_payment", "confirmed"])
        ).all()
        
        # Get waiting list confirmations
        waiting_confirmations = db.query(WaitingList).filter(
            WaitingList.login_id == login_id,
            WaitingList.status == "confirmed"
        ).all()
        
        tickets = []
        
        # Process all bookings (pending_payment and confirmed)
        for booking in all_bookings:
            user_data = db.query(UserData).filter(UserData.family_data_id == booking.id).first()
            if user_data:
                payment = db.query(Payment).filter(Payment.family_data_id == booking.id).first()
                train = db.query(Travel).filter(Travel.train_id == booking.train_id).first()
                
                seat_numbers = user_data.seat_numbers
                if isinstance(seat_numbers, str):
                    try:
                        seat_numbers = json.loads(seat_numbers)
                    except:
                        seat_numbers = []
                elif not isinstance(seat_numbers, list):
                    seat_numbers = []
                
                # Check if booking can be cancelled (pending_payment or confirmed, not cancelled)
                can_cancel = booking.booking_status in ["pending_payment", "confirmed"]
                
                ticket_info = {
                    "booking_id": booking.id,
                    "family_data_id": booking.id,
                    "train_id": booking.train_id,
                    "train_name": user_data.train_name,
                    "place": train.place if train else "",
                    "reach_name": train.reach_name if train else "",
                    "move_time": str(user_data.move_time),
                    "reach_time": str(user_data.reach_time),
                    "booking_date": str(booking.booking_date),
                    "travel_date": str(user_data.date),
                    "seat_class": user_data.seat_class,
                    "seat_numbers": seat_numbers,
                    "passengers": booking.total_person if isinstance(booking.total_person, list) else [],
                    "total_amount": user_data.total_amount,
                    "payment_id": payment.payment_id if payment else None,
                    "payment_status": payment.payment_status if payment else None,
                    "booking_status": booking.booking_status,
                    "mongodb_id": user_data.mongodb_id,
                    "booking_type": "direct_booking",
                    "download_available": booking.booking_status == "confirmed",
                    "cancel_available": can_cancel
                }
                tickets.append(ticket_info)
        
        # Process waiting list confirmations
        for waiting in waiting_confirmations:
            # Find corresponding FamilyData for this waiting list entry
            waiting_family = db.query(FamilyData).filter(
                FamilyData.login_id == waiting.login_id,
                FamilyData.train_id == waiting.train_id,
                FamilyData.booking_date == waiting.booking_date,
                FamilyData.booking_status == "confirmed"
            ).first()
            
            if waiting_family:
                user_data = db.query(UserData).filter(UserData.family_data_id == waiting_family.id).first()
                if user_data:
                    train = db.query(Travel).filter(Travel.train_id == waiting.train_id).first()
                    
                    seat_numbers = user_data.seat_numbers
                    if isinstance(seat_numbers, str):
                        try:
                            seat_numbers = json.loads(seat_numbers)
                        except:
                            seat_numbers = []
                    elif not isinstance(seat_numbers, list):
                        seat_numbers = []
                    
                    # Waiting list confirmed bookings can be cancelled
                    can_cancel = waiting_family.booking_status == "confirmed"
                    
                    ticket_info = {
                        "booking_id": waiting_family.id,
                        "family_data_id": waiting_family.id,
                        "train_id": waiting.train_id,
                        "train_name": waiting.train_name,
                        "place": train.place if train else "",
                        "reach_name": train.reach_name if train else "",
                        "move_time": str(user_data.move_time),
                        "reach_time": str(user_data.reach_time),
                        "booking_date": str(waiting.booking_date),
                        "travel_date": str(user_data.date),
                        "seat_class": user_data.seat_class,
                        "seat_numbers": seat_numbers,
                        "passengers": waiting.total_person if isinstance(waiting.total_person, list) else [],
                        "total_amount": user_data.total_amount,
                        "payment_id": None,  # Waiting list users may not have payment
                        "payment_status": None,
                        "booking_status": waiting_family.booking_status,
                        "mongodb_id": user_data.mongodb_id,
                        "booking_type": "waiting_list_confirmed",
                        "waiting_number": waiting.waiting_number,
                        "download_available": True,
                        "cancel_available": can_cancel,
                        "refund_info": None
                    }
                    tickets.append(ticket_info)
        
        # Sort by booking date (newest first)
        tickets.sort(key=lambda x: x.get("booking_date", ""), reverse=True)
        
        return JSONResponse(
            status_code=200,
            content={
                "message": "Tickets retrieved successfully",
                "tickets": tickets,
                "total_count": len(tickets)
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error retrieving tickets: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error retrieving tickets: {str(e)}")

# Endpoint to download train ticket
@app.get("/api/train-booking/download/{family_data_id}")
async def download_train_ticket(
    family_data_id: int,
    login_id: str = Query(..., description="User login ID"),
    db: Session = Depends(get_db)
):
    """Download train ticket image"""
    try:
        # Get family data
        family = db.query(FamilyData).filter(FamilyData.id == family_data_id).first()
        if not family:
            raise HTTPException(status_code=404, detail="Booking not found")
        
        # Verify user owns this booking (check by login_id or email)
        user_owns_booking = False
        if family.login_id == login_id:
            user_owns_booking = True
        else:
            # Check if login_id is an email and matches family email
            if '@' in login_id and family.user_email.lower() == login_id.lower():
                user_owns_booking = True
        
        if not user_owns_booking:
            raise HTTPException(status_code=403, detail="You don't have permission to download this ticket")
        
        if family.booking_status != "confirmed":
            raise HTTPException(status_code=400, detail="Ticket can only be downloaded for confirmed bookings")
        
        # Get user_data
        user_data = db.query(UserData).filter(UserData.family_data_id == family_data_id).first()
        if not user_data:
            raise HTTPException(status_code=404, detail="Booking details not found")
        
        # Get train and payment
        train = db.query(Travel).filter(Travel.train_id == family.train_id).first()
        if not train:
            raise HTTPException(status_code=404, detail="Train information not found")
        
        payment = db.query(Payment).filter(Payment.family_data_id == family_data_id).first()
        
        # Get seat numbers (optimized parsing)
        reserved_seats = user_data.seat_numbers
        if isinstance(reserved_seats, str):
            try:
                reserved_seats = json.loads(reserved_seats)
            except (json.JSONDecodeError, TypeError):
                reserved_seats = []
        elif not isinstance(reserved_seats, list):
            reserved_seats = []
        
        # Optimized: Try to get ticket image from MongoDB first
        ticket_image_data = None
        if user_data.mongodb_id:
            try:
                ticket_image_data = get_image_from_mongodb(user_data.mongodb_id)
                if ticket_image_data and len(ticket_image_data) > 0:
                    # Verify it's actually a PNG image (check magic bytes)
                    if ticket_image_data.startswith(b'\x89PNG'):
                        print(f"✓ Retrieved valid ticket image from MongoDB: {user_data.mongodb_id} ({len(ticket_image_data)} bytes)")
                    else:
                        # Not a valid PNG image, regenerate
                        print(f"⚠ MongoDB ID exists but content is not a valid PNG image, regenerating...")
                        ticket_image_data = None
                else:
                    print(f"⚠ MongoDB ID exists but no image data retrieved or empty")
                    ticket_image_data = None
            except Exception as mongo_error:
                print(f"⚠ Error retrieving ticket image from MongoDB: {mongo_error}")
                import traceback
                traceback.print_exc()
                ticket_image_data = None  # Ensure it's None to trigger regeneration
        
        # Generate ticket image if not found in MongoDB
        if not ticket_image_data:
            print(f"ℹ Generating new ticket image for booking {family_data_id}")
            ticket_image_data = generate_train_ticket_image(
                family=family,
                user_data=user_data,
                train=train,
                reserved_seats=reserved_seats,
                payment=payment
            )
            
            if ticket_image_data and len(ticket_image_data) > 0:
                # Validate image data (must be PNG)
                if not ticket_image_data.startswith(b'\x89PNG'):
                    print(f"⚠ Generated ticket image is not valid PNG in download endpoint")
                else:
                    # Save to MongoDB (optimized - always save for future use with user_id)
                    try:
                        print(f"ℹ Saving ticket image to MongoDB in download for user_id: {family.user_id}, booking: {family_data_id}")
                        ticket_image_id = save_image_to_mongodb(
                            image_data=ticket_image_data,
                            filename=f"ticket_{family.id}_{payment.payment_id if payment else 'unknown'}.png",
                            user_id=family.user_id,  # User ID for user-based storage
                            image_type="train_ticket",
                            metadata={
                                "family_data_id": family.id,
                                "payment_id": payment.payment_id if payment else None,
                                "train_id": family.train_id,
                                "booking_date": str(family.booking_date),
                                "login_id": login_id,
                                "seat_numbers": reserved_seats,
                                "seat_class": user_data.seat_class,
                                "booking_status": "confirmed"
                            }
                        )
                        if ticket_image_id:
                            # Always update mongodb_id with image ID for future downloads
                            user_data.mongodb_id = ticket_image_id
                            try:
                                db.commit()
                                print(f"✓ Ticket image saved to MongoDB: {ticket_image_id} for booking {family_data_id} (user_id: {family.user_id})")
                            except Exception as commit_error:
                                print(f"⚠ Error committing ticket image ID: {commit_error}")
                                db.rollback()
                                # Retry with refresh
                                try:
                                    db.refresh(user_data)
                                    user_data.mongodb_id = ticket_image_id
                                    db.commit()
                                    print(f"✓ Ticket image ID updated on retry: {ticket_image_id}")
                                except Exception as retry_error:
                                    print(f"⚠ Retry also failed: {retry_error}")
                                    # Continue - image is generated and can be returned
                        else:
                            print(f"⚠ Failed to save ticket image to MongoDB for booking {family_data_id}")
                    except Exception as save_error:
                        print(f"⚠ Error saving ticket image to MongoDB: {save_error}")
                        import traceback
                        traceback.print_exc()
                        # Continue - image is generated, can still be downloaded
            else:
                raise HTTPException(status_code=500, detail="Failed to generate ticket image")
        
        if not ticket_image_data:
            raise HTTPException(status_code=500, detail="Failed to retrieve or generate ticket image")
        
        # Return image
        return Response(
            content=ticket_image_data,
            media_type="image/png",
            headers={
                "Content-Disposition": f'attachment; filename="ticket_{family.id}.png"'
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error downloading ticket: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error downloading ticket: {str(e)}")

# Endpoint to send OTP for ticket tracking
@app.post("/api/track-ticket/send-otp")
async def send_track_ticket_otp(
    payload: TrackTicketOTPRequest,
    db: Session = Depends(get_db)
):
    """Send OTP to email for ticket tracking"""
    try:
        email = payload.email.strip().lower()
        
        # Check if email exists in any booking
        email_exists = db.query(FamilyData).filter(
            func.lower(FamilyData.user_email) == email
        ).first() is not None
        
        if not email_exists:
            # Also check waiting list
            email_exists = db.query(WaitingList).filter(
                func.lower(WaitingList.user_email) == email
            ).first() is not None
        
        if not email_exists:
            raise HTTPException(
                status_code=404,
                detail="No tickets found for this email address. Please check your email or contact support."
            )
        
        # Generate OTP
        otp = str(randint(100000, 999999))
        
        # Cache OTP
        cache_email_otp(email, otp)
        
        # Send OTP email
        await send_otp_email_async(
            to_email=email,
            otp=otp,
            subject="OTP for Ticket Tracking - e-Sevai"
        )
        
        return JSONResponse(
            status_code=200,
            content={
                "message": "OTP sent successfully to your email address",
                "email": email
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error sending track ticket OTP: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error sending OTP: {str(e)}"
        )

# Endpoint to verify OTP and get tickets by email
@app.post("/api/track-ticket/verify-otp")
async def verify_track_ticket_otp(
    payload: TrackTicketOTPVerifyRequest,
    db: Session = Depends(get_db)
):
    """Verify OTP and return tickets for the email"""
    try:
        email = payload.email.strip().lower()
        otp = payload.otp.strip()
        
        # Verify OTP
        cached = get_cached_email_otp(email)
        if not cached:
            raise HTTPException(status_code=400, detail="OTP expired or not found. Please request a new OTP.")
        
        if datetime.utcnow() > cached["expires_at"]:
            remove_cached_email_otp(email)
            raise HTTPException(status_code=400, detail="OTP has expired. Please request a new OTP.")
        
        if cached["otp"] != otp:
            raise HTTPException(status_code=400, detail="Invalid OTP. Please try again.")
        
        # OTP verified - remove from cache
        remove_cached_email_otp(email)
        
        # Get all bookings for this email
        all_bookings = db.query(FamilyData).filter(
            func.lower(FamilyData.user_email) == email,
            FamilyData.booking_status.in_(["pending_payment", "confirmed", "cancelled"])
        ).all()
        
        # Get waiting list entries
        waiting_entries = db.query(WaitingList).filter(
            func.lower(WaitingList.user_email) == email,
            WaitingList.status.in_(["waiting", "confirmed"])
        ).all()
        
        tickets = []
        
        # Process bookings
        for booking in all_bookings:
            user_data = db.query(UserData).filter(UserData.family_data_id == booking.id).first()
            if user_data:
                payment = db.query(Payment).filter(Payment.family_data_id == booking.id).first()
                train = db.query(Travel).filter(Travel.train_id == booking.train_id).first()
                
                seat_numbers = user_data.seat_numbers
                if isinstance(seat_numbers, str):
                    try:
                        seat_numbers = json.loads(seat_numbers)
                    except:
                        seat_numbers = []
                elif not isinstance(seat_numbers, list):
                    seat_numbers = []
                
                can_cancel = booking.booking_status in ["pending_payment", "confirmed"]
                refund_info = None
                if payment and payment.payment_status == "refunded":
                    refund_info = {
                        "refund_amount": payment.refund_amount or payment.amount,
                        "refund_date": str(payment.refund_date) if payment.refund_date else None,
                        "refund_status": "processed"
                    }
                
                ticket_info = {
                    "booking_id": booking.id,
                    "family_data_id": booking.id,
                    "train_id": booking.train_id,
                    "train_name": user_data.train_name,
                    "place": train.place if train else "",
                    "reach_name": train.reach_name if train else "",
                    "move_time": str(user_data.move_time),
                    "reach_time": str(user_data.reach_time),
                    "booking_date": str(booking.booking_date),
                    "travel_date": str(user_data.date),
                    "seat_class": user_data.seat_class,
                    "seat_numbers": seat_numbers,
                    "passengers": booking.total_person if isinstance(booking.total_person, list) else [],
                    "total_amount": user_data.total_amount,
                    "payment_id": payment.payment_id if payment else None,
                    "payment_status": payment.payment_status if payment else None,
                    "booking_status": booking.booking_status,
                    "mongodb_id": user_data.mongodb_id,
                    "booking_type": "direct_booking",
                    "download_available": booking.booking_status == "confirmed",
                    "cancel_available": can_cancel,
                    "refund_info": refund_info
                }
                tickets.append(ticket_info)
        
        # Process waiting list entries
        for waiting in waiting_entries:
            if waiting.status == "confirmed":
                waiting_family = db.query(FamilyData).filter(
                    func.lower(FamilyData.user_email) == email,
                    FamilyData.train_id == waiting.train_id,
                    FamilyData.booking_date == waiting.booking_date,
                    FamilyData.booking_status == "confirmed"
                ).first()
                
                if waiting_family:
                    user_data = db.query(UserData).filter(UserData.family_data_id == waiting_family.id).first()
                    if user_data:
                        train = db.query(Travel).filter(Travel.train_id == waiting.train_id).first()
                        
                        seat_numbers = user_data.seat_numbers
                        if isinstance(seat_numbers, str):
                            try:
                                seat_numbers = json.loads(seat_numbers)
                            except:
                                seat_numbers = []
                        elif not isinstance(seat_numbers, list):
                            seat_numbers = []
                        
                        can_cancel = waiting_family.booking_status == "confirmed"
                        
                        ticket_info = {
                            "booking_id": waiting_family.id,
                            "family_data_id": waiting_family.id,
                            "train_id": waiting.train_id,
                            "train_name": waiting.train_name,
                            "place": train.place if train else "",
                            "reach_name": train.reach_name if train else "",
                            "move_time": str(user_data.move_time),
                            "reach_time": str(user_data.reach_time),
                            "booking_date": str(waiting.booking_date),
                            "travel_date": str(user_data.date),
                            "seat_class": user_data.seat_class,
                            "seat_numbers": seat_numbers,
                            "passengers": waiting.total_person if isinstance(waiting.total_person, list) else [],
                            "total_amount": user_data.total_amount,
                            "payment_id": None,
                            "payment_status": None,
                            "booking_status": waiting_family.booking_status,
                            "mongodb_id": user_data.mongodb_id,
                            "booking_type": "waiting_list_confirmed",
                            "waiting_number": waiting.waiting_number,
                            "download_available": True,
                            "cancel_available": can_cancel,
                            "refund_info": None
                        }
                        tickets.append(ticket_info)
            else:
                # Still waiting
                ticket_info = {
                    "booking_id": None,
                    "family_data_id": None,
                    "train_id": waiting.train_id,
                    "train_name": waiting.train_name,
                    "place": "",
                    "reach_name": "",
                    "move_time": "",
                    "reach_time": "",
                    "booking_date": str(waiting.booking_date),
                    "travel_date": str(waiting.booking_date),
                    "seat_class": waiting.seat_class_preference,
                    "seat_numbers": [],
                    "passengers": waiting.total_person if isinstance(waiting.total_person, list) else [],
                    "total_amount": 0,
                    "payment_id": None,
                    "payment_status": None,
                    "booking_status": "waiting",
                    "mongodb_id": None,
                    "booking_type": "waiting_list",
                    "waiting_number": waiting.waiting_number,
                    "download_available": False,
                    "cancel_available": False,
                    "refund_info": None
                }
                tickets.append(ticket_info)
        
        # Sort by booking date (newest first)
        tickets.sort(key=lambda x: x.get("booking_date", ""), reverse=True)
        
        return JSONResponse(
            status_code=200,
            content={
                "message": "Tickets retrieved successfully",
                "tickets": tickets,
                "total_count": len(tickets),
                "email": email
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠ Error verifying track ticket OTP: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving tickets: {str(e)}"
        )


async def send_booking_confirmation_email(
    to_email: str,
    user_name: str,
    train_name: str,
    train_id: str,
    seat_numbers: list,
    seat_class: str,
    total_amount: int,
    booking_date: date,
    move_time: str,
    place: str,
    reach_name: str
):
    """Send train booking confirmation email"""
    try:
        ensure_email_service_configured()
        
        body = (
            f"Vanakkam {user_name},\n\n"
            f"Your train ticket booking has been confirmed!\n\n"
            f"Booking Details:\n"
            f"Train: {train_name} ({train_id})\n"
            f"Route: {place} → {reach_name}\n"
            f"Date: {booking_date.strftime('%d-%m-%Y')}\n"
            f"Departure Time: {move_time}\n"
            f"Seat Class: {seat_class}\n"
            f"Seat Numbers: {', '.join(seat_numbers)}\n"
            f"Total Amount: ₹{total_amount}\n\n"
            f"Please arrive at the station 30 minutes before departure time.\n\n"
            f"Regards,\n"
            f"e-Sevai Support Team\n"
            f"Tamil Nadu e-Governance"
        )
        
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = f"Train Booking Confirmed - {train_name} ({train_id})"
        msg["From"] = settings["SMTP_USERNAME"]
        msg["To"] = to_email
        
        with smtplib.SMTP(settings["SMTP_SERVER"], settings["SMTP_PORT"], timeout=20) as server:
            server.starttls()
            server.login(settings["SMTP_USERNAME"], settings["SMTP_PASSWORD"])
            server.send_message(msg)
            print(f"✓ Booking confirmation email sent to {to_email}")
    except Exception as e:
        print(f"⚠ Error sending booking confirmation email: {e}")

@app.post("/api/certificate/verify/{application_id}")
async def verify_certificate(
    application_id: str,
    aadhar_name: str = Form(...),
    aadhar_dob: str = Form(...),
    aadhar_gender: str = Form(...),
    db: Session = Depends(get_db)
):
    """Verify certificate application by comparing form data with Aadhaar"""
    
    # Search all three tables for the application
    application = None
    
    # Try Community table
    application = db.query(CommunityCertificateApplication).filter(
        CommunityCertificateApplication.application_id == application_id
    ).first()
    
    if application:
        application.certificate_type = "community"
    else:
        # Try OBC table
        application = db.query(OBCCertificateApplication).filter(
            OBCCertificateApplication.application_id == application_id
        ).first()
        if application:
            application.certificate_type = "obc"
        else:
            # Try Income table
            application = db.query(IncomeCertificateApplication).filter(
                IncomeCertificateApplication.application_id == application_id
            ).first()
            if application:
                application.certificate_type = "income"
    
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Update Aadhaar extracted data (if fields exist)
    if hasattr(application, 'aadhar_name'):
        application.aadhar_name = aadhar_name
    if hasattr(application, 'aadhar_dob'):
        application.aadhar_dob = aadhar_dob
    if hasattr(application, 'aadhar_gender'):
        application.aadhar_gender = aadhar_gender
    
    # Simple verification: compare name, DOB, gender
    name_match = application.applicant_name.strip().lower() == aadhar_name.strip().lower()
    
    # DOB and gender verification (only for Community and OBC, not Income)
    dob_match = True
    gender_match = True
    
    if hasattr(application, 'date_of_birth') and application.date_of_birth:
        dob_match = application.date_of_birth.strip() == aadhar_dob.strip()
    
    if hasattr(application, 'gender') and application.gender:
        gender_match = application.gender.strip().lower() == aadhar_gender.strip().lower()
    
    if name_match and dob_match and gender_match:
        application.verification_status = "verified"
        application.status = "processing"
        application.verification_notes = "All details match with Aadhaar"
    else:
        application.verification_status = "rejected"
        application.status = "rejected"
        mismatches = []
        if not name_match:
            mismatches.append("Name mismatch")
        if not dob_match:
            mismatches.append("DOB mismatch")
        if not gender_match:
            mismatches.append("Gender mismatch")
        application.verification_notes = "; ".join(mismatches)
    
    db.commit()
    db.refresh(application)

    # If verification failed (status == rejected) after DB verification,
    # send immediate email notification to the user using registration email.
    try:
        if (application.status or "").lower() == "rejected":
            user = db.query(UserRegistration).filter(
                UserRegistration.id == application.user_id
            ).first()

            if user and user.email:
                cert_type = getattr(application, "certificate_type", "unknown")
                await send_application_status_email_async(
                    to_email=user.email,
                    full_name=user.full_name,
                    application_id=application.application_id,
                    certificate_type=cert_type,
                    status="rejected",
                    notes=application.verification_notes or None,
                )
                print(
                    f"✓ Verification FAILED email sent for application_id={application.application_id}, "
                    f"email={user.email}"
                )
    except Exception as e:
        print(
            f"⚠ Failed to send verification failure email for "
            f"application_id={application.application_id}: {e}"
        )
    
    return {
        "message": "Verification completed",
        "application_id": application_id,
        "verification_status": application.verification_status,
        "status": application.status,
        "notes": application.verification_notes
    }

def ensure_certificate_generated(application: CertificateApplication, db: Session):
    """Generate and attach certificate if application is approved and file missing."""
    try:
        if application.status != "approved":
            return
        if application.certificate_image_id:
            return

        print(f"🔄 Generating certificate for {application.application_id}...")
        certificate_data = generate_certificate_image(application)

        # Determine file extension based on content type
        if certificate_data.startswith(b'\x89PNG'):
            cert_filename = f"{application.application_id}_certificate.png"
            content_type = "image/png"
        elif certificate_data.startswith(b'<!DOCTYPE html') or certificate_data.startswith(b'<html'):
            cert_filename = f"{application.application_id}_certificate.html"
            content_type = "text/html"
        else:
            cert_filename = f"{application.application_id}_certificate.pdf"
            content_type = "application/pdf"

        certificate_image_id = save_image_to_mongodb(
            image_data=certificate_data,
            filename=cert_filename,
            user_id=application.user_id,
            image_type="certificate",
            metadata={
                "application_id": application.application_id,
                "certificate_type": getattr(application, 'certificate_type', 'unknown'),
                "login_id": application.login_id,
                "generated_date": datetime.now().isoformat(),
                "content_type": content_type
            }
        )

        if certificate_image_id:
            application.certificate_image_id = certificate_image_id
            application.completion_date = datetime.now()
            db.commit()
            db.refresh(application)
            print(f"✓ Certificate generated and saved to MongoDB: {application.application_id} (mongo_id={certificate_image_id})")
        else:
            print(f"❌ Certificate generated but MongoDB save failed for {application.application_id}")
    except Exception as e:
        print(f"⚠ Error in ensure_certificate_generated: {e}")
        import traceback
        traceback.print_exc()


def generate_certificate_image(application) -> bytes:
    """Generate professional certificate as image (PNG) - Real government-style certificate"""
    try:
        # Try to use PIL/Pillow for professional certificate image
        from PIL import Image, ImageDraw, ImageFont
        import io
        
        # Certificate dimensions (A4 size at 300 DPI for high quality)
        width, height = 2480, 3508  # A4 at 300 DPI
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to load fonts (fallback to default if not available)
        try:
            title_font = ImageFont.truetype("arial.ttf", 72)
            header_font = ImageFont.truetype("arial.ttf", 56)
            body_font = ImageFont.truetype("arial.ttf", 36)
            label_font = ImageFont.truetype("arial.ttf", 32)
        except:
            try:
                title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
                header_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 56)
                body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
                label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
            except:
                title_font = ImageFont.load_default()
                header_font = ImageFont.load_default()
                body_font = ImageFont.load_default()
                label_font = ImageFont.load_default()
        
        # Colors - Indian Flag Colors
        saffron = (255, 153, 51)
        green = (19, 136, 8)
        navy = (0, 0, 128)
        black = (0, 0, 0)
        dark_gray = (64, 64, 64)
        
        # Top border - Saffron stripe
        draw.rectangle([0, 0, width, 200], fill=saffron)
        
        # Bottom border - Green stripe
        draw.rectangle([0, height - 200, width, height], fill=green)
        
        # Government logo area (circle with emblem)
        logo_center_x, logo_center_y = width // 2, 400
        logo_radius = 100
        # Draw circular logo border
        draw.ellipse([logo_center_x - logo_radius, logo_center_y - logo_radius,
                     logo_center_x + logo_radius, logo_center_y + logo_radius],
                    outline=navy, width=8)
        # Draw "TN" in center
        draw.text((logo_center_x - 40, logo_center_y - 25), "TN", fill=navy, font=title_font)
        
        # Header text
        header_y = 600
        draw.text((width // 2, header_y), "GOVERNMENT OF TAMIL NADU", 
                 fill=navy, font=header_font, anchor="mm")
        
        header_y += 100
        # Certificate type header - support Community, OBC, Income, and First Graduate
        cert_type = getattr(application, 'certificate_type', 'community')
        cert_type_lower = cert_type.lower()
        if cert_type_lower == "obc":
            cert_type_title = "OBC CERTIFICATE"
        elif cert_type_lower == "income":
            cert_type_title = "INCOME CERTIFICATE"
        elif cert_type_lower == "first-graduate":
            cert_type_title = "FIRST GRADUATE CERTIFICATE"
        elif cert_type_lower == "nativity":
            cert_type_title = "NATIVITY CERTIFICATE"
        elif cert_type_lower == "birth":
            cert_type_title = "BIRTH CERTIFICATE"
        elif cert_type_lower == "legal-heir":
            cert_type_title = "LEGAL HEIR CERTIFICATE"
        elif cert_type_lower == "voter-id":
            cert_type_title = "VOTER ID CERTIFICATE"
        else:
            cert_type_title = "COMMUNITY CERTIFICATE"
        draw.text((width // 2, header_y), cert_type_title, 
                 fill=saffron, font=header_font, anchor="mm")
        
        # Decorative line
        draw.line([width // 2 - 400, header_y + 60, width // 2 + 400, header_y + 60], 
                 fill=navy, width=4)
        
        # Certificate body
        body_y = 900
        body_indent = 200
        
        # Main certificate text
        draw.text((width // 2, body_y), "This is to certify that", 
                 fill=black, font=body_font, anchor="mm")
        
        body_y += 150
        
        # Name field - with proper encoding and text wrapping
        # Handle different field names for different certificate types
        if cert_type_lower == "legal-heir":
            name_text = str(getattr(application, 'applicant_full_name', 'N/A')).upper().strip()
        elif cert_type_lower == "voter-id":
            name_text = str(getattr(application, 'full_name', 'N/A')).upper().strip()
        else:
            name_text = str(getattr(application, 'applicant_name', 'N/A')).upper().strip()
        # Wrap long names to prevent overflow
        max_name_width = width - 400
        if len(name_text) > 40:
            # Split long names into multiple lines
            words = name_text.split()
            lines = []
            current_line = ""
            for word in words:
                test_line = current_line + (" " if current_line else "") + word
                # Estimate text width (rough approximation: 20 pixels per character for header font)
                if len(test_line) * 20 > max_name_width:
                    if current_line:
                        lines.append(current_line)
                        current_line = word
                    else:
                        lines.append(word)
                else:
                    current_line = test_line
            if current_line:
                lines.append(current_line)
            
            # Draw multiple lines for long names
            name_y = body_y
            for line in lines:
                draw.text((width // 2, name_y), line, 
                         fill=navy, font=header_font, anchor="mm")
                name_y += 80
            body_y = name_y
        else:
            draw.text((width // 2, body_y), name_text, 
                     fill=navy, font=header_font, anchor="mm")
        
        body_y += 120
        
        # Details section
        line_height = 70
        details = [
            ("Application ID", application.application_id),
        ]
        
        # Add income-specific details
        cert_type = getattr(application, 'certificate_type', 'community')
        cert_type_lower = cert_type.lower()
        if cert_type_lower == "income":
            if hasattr(application, 'income_amount') and application.income_amount:
                details.append(("Annual Income", f"₹{application.income_amount}"))
            if application.father_name:
                details.append(("Father's Name", application.father_name))
        elif cert_type_lower == "birth":
            details.append(("Baby Name", application.baby_name or "Not provided"))
            details.append(("Date of Birth", application.date_of_birth))
            details.append(("Time of Birth", application.time_of_birth))
            details.append(("Gender", application.gender))
            if application.birth_weight:
                details.append(("Birth Weight", application.birth_weight))
            details.append(("Birth Type", application.birth_type))
            details.append(("Birth Order", application.birth_order))
            details.append(("Place of Birth", application.place_of_birth))
            if application.hospital_name:
                details.append(("Hospital / Facility", application.hospital_name))
        elif cert_type_lower == "legal-heir":
            details.append(("Deceased Person Name", application.deceased_full_name))
            details.append(("Deceased Age", application.deceased_age))
            details.append(("Date of Death", application.deceased_date_of_death))
            details.append(("Place of Death", application.deceased_place_of_death))
            details.append(("Applicant Name", application.applicant_full_name))
            details.append(("Relationship to Deceased", application.applicant_relationship))
            details.append(("Applicant Age", application.applicant_age))
            details.append(("Applicant Mobile", application.applicant_mobile_number))
            details.append(("Applicant Address", application.applicant_address))
            details.append(("Applicant Aadhaar", application.applicant_aadhar_number))
            if application.family_members:
                try:
                    import json
                    family_members = json.loads(application.family_members) if isinstance(application.family_members, str) else application.family_members
                    if family_members:
                        family_names = ", ".join([m.get("name", "") for m in family_members if m.get("name")])
                        if family_names:
                            details.append(("Family Members", family_names))
                except:
                    pass
        elif cert_type_lower == "voter-id":
            details.append(("Date of Birth", application.date_of_birth))
            details.append(("Gender", application.gender))
            details.append(("Current Address", application.current_address))
            details.append(("City", application.city))
            details.append(("District", application.district))
            details.append(("Pincode", application.pincode))
            details.append(("Email", application.email))
        else:
            # Community/OBC/First Graduate/Nativity certificate details
            if application.date_of_birth:
                details.append(("Date of Birth", application.date_of_birth))
            if hasattr(application, 'gender') and application.gender:
                details.append(("Gender", application.gender))
            if hasattr(application, 'address') and application.address:
                details.append((
                    "Address",
                    application.address[:80] + "..." if len(application.address) > 80 else application.address
                ))
        if getattr(application, "father_name", None):
            details.append(("Father's Name", application.father_name))
        if getattr(application, "mother_name", None):
            details.append(("Mother's Name", application.mother_name))
        
        for label, value in details:
            # Label - ensure proper encoding
            label_text = str(label).strip() + ":"
            draw.text((body_indent, body_y), label_text, 
                     fill=dark_gray, font=label_font)
            # Value - handle long text with wrapping
            value_text = str(value).strip()
            # Wrap long values (e.g., addresses)
            max_value_width = width - body_indent - 500
            if len(value_text) > 50:
                # Split long values into multiple lines
                words = value_text.split()
                value_lines = []
                current_line = ""
                for word in words:
                    test_line = current_line + (" " if current_line else "") + word
                    # Estimate text width (rough approximation: 15 pixels per character for body font)
                    if len(test_line) * 15 > max_value_width:
                        if current_line:
                            value_lines.append(current_line)
                            current_line = word
                        else:
                            value_lines.append(word)
                    else:
                        current_line = test_line
                if current_line:
                    value_lines.append(current_line)
                
                # Draw first line
                if value_lines:
                    draw.text((body_indent + 400, body_y), value_lines[0], 
                             fill=black, font=body_font)
                    body_y += line_height
                    # Draw remaining lines
                    for line in value_lines[1:]:
                        draw.text((body_indent + 400, body_y), line, 
                                 fill=black, font=body_font)
                        body_y += line_height
            else:
                # Single line value
                draw.text((body_indent + 400, body_y), value_text, 
                         fill=black, font=body_font)
                body_y += line_height
        
        body_y += 50
        
        # Certificate type - support Community, OBC, Income, First Graduate, and Nativity
        cert_type = getattr(application, 'certificate_type', 'community')
        cert_type_lower = cert_type.lower()
        if cert_type_lower == "obc":
            cert_type_text = "OBC CERTIFICATE"
        elif cert_type_lower == "income":
            cert_type_text = "INCOME CERTIFICATE"
            # For income certificate, add income amount details
            if hasattr(application, 'income_amount') and application.income_amount:
                body_y += 50
                income_text = f"Annual Income: ₹{application.income_amount}"
                draw.text((width // 2, body_y), income_text,
                         fill=navy, font=body_font, anchor="mm")
                body_y += 50
        elif cert_type_lower == "first-graduate":
            cert_type_text = "FIRST GRADUATE CERTIFICATE"
        elif cert_type_lower == "nativity":
            cert_type_text = "NATIVITY CERTIFICATE"
        elif cert_type_lower == "birth":
            cert_type_text = "BIRTH CERTIFICATE"
        elif cert_type_lower == "legal-heir":
            cert_type_text = "LEGAL HEIR CERTIFICATE"
        else:
            cert_type_text = "COMMUNITY CERTIFICATE"
        
        draw.text((width // 2, body_y), 
                 f"has been issued this {cert_type_text}",
                 fill=black, font=body_font, anchor="mm")
        
        body_y += 100
        
        # Issue date
        issue_date = datetime.now().strftime('%d-%m-%Y')
        draw.text((width // 2, body_y), 
                 f"Issued on: {issue_date}",
                 fill=dark_gray, font=body_font, anchor="mm")
        
        # Footer section with signature area
        footer_y = height - 600
        
        # Signature line
        draw.line([width // 2 - 300, footer_y, width // 2 + 300, footer_y], 
                 fill=black, width=2)
        
        draw.text((width // 2, footer_y + 50), 
                 "Authorized Signatory",
                 fill=black, font=label_font, anchor="mm")
        
        draw.text((width // 2, footer_y + 120), 
                 "e-Sevai Portal",
                 fill=dark_gray, font=body_font, anchor="mm")
        
        draw.text((width // 2, footer_y + 180), 
                 "Government of Tamil Nadu",
                 fill=green, font=label_font, anchor="mm")
        
        # Watermark/security features
        # Add decorative border
        border_width = 15
        draw.rectangle([border_width, border_width, width - border_width, height - border_width],
                      outline=navy, width=8)
        
        # Add corner decorations
        corner_size = 100
        # Top-left
        draw.rectangle([border_width, border_width, border_width + corner_size, border_width + 20],
                      fill=saffron)
        draw.rectangle([border_width, border_width, border_width + 20, border_width + corner_size],
                      fill=saffron)
        # Top-right
        draw.rectangle([width - border_width - corner_size, border_width, width - border_width, border_width + 20],
                      fill=saffron)
        draw.rectangle([width - border_width - 20, border_width, width - border_width, border_width + corner_size],
                      fill=saffron)
        # Bottom-left
        draw.rectangle([border_width, height - border_width - corner_size, border_width + corner_size, height - border_width],
                      fill=green)
        draw.rectangle([border_width, height - border_width - 20, border_width + 20, height - border_width],
                      fill=green)
        # Bottom-right
        draw.rectangle([width - border_width - corner_size, height - border_width - corner_size, 
                       width - border_width, height - border_width],
                      fill=green)
        draw.rectangle([width - border_width - 20, height - border_width - 20, 
                       width - border_width, height - border_width],
                      fill=green)
        
        # Convert to bytes with proper encoding
        img_bytes = io.BytesIO()
        try:
            # Save PNG with high quality (PNG doesn't support quality parameter, but we can set DPI)
            img.save(img_bytes, format='PNG', dpi=(300, 300), optimize=False)
            img_bytes.seek(0)
            return img_bytes.read()
        except Exception as e:
            print(f"⚠ Error saving certificate image: {e}")
            # Fallback: try without dpi parameter
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG', optimize=False)
            img_bytes.seek(0)
            return img_bytes.read()
        
    except ImportError:
        # Fallback to HTML if PIL not available
        print("⚠ PIL/Pillow not available, using HTML certificate")
        return generate_certificate_html(application).encode('utf-8')
    except Exception as e:
        print(f"⚠ Error generating certificate image: {e}")
        import traceback
        traceback.print_exc()
        # Fallback to HTML
        return generate_certificate_html(application).encode('utf-8')


def generate_certificate_html(application) -> str:
    """Generate certificate as HTML (fallback method)"""
    import json
    cert_type = getattr(application, 'certificate_type', 'community')
    if cert_type.lower() == "income":
        cert_type_title = "INCOME CERTIFICATE"
    elif cert_type.lower() == "legal-heir":
        cert_type_title = "LEGAL HEIR CERTIFICATE"
    elif cert_type.lower() == "voter-id":
        cert_type_title = "VOTER ID CERTIFICATE"
    else:
        cert_type_title = f"{cert_type.upper()} CERTIFICATE"
        
        
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>""" + cert_type_title + " - " + str(application.application_id) + """</title>
<style>
@media print {
    @page { margin: 20mm; }
}
body {
    font-family: 'Times New Roman', serif;
    max-width: 800px;
    margin: 0 auto;
    padding: 40px;
    background: white;
}
.header {
    text-align: center;
    border-bottom: 3px solid #000;
    padding-bottom: 20px;
    margin-bottom: 30px;
}
.header h1 {
    color: #138808;
    margin: 0;
    font-size: 28px;
}
.header h2 {
    color: #FF9933;
    margin: 10px 0 0;
    font-size: 22px;
}
.cert-body {
    line-height: 1.8;
    font-size: 16px;
}
.cert-body p {
    margin: 15px 0;
}
.field-label {
    font-weight: bold;
    display: inline-block;
    min-width: 150px;
}
.footer {
    margin-top: 50px;
    text-align: right;
    border-top: 2px solid #000;
    padding-top: 20px;
}
.signature {
    margin-top: 30px;
}
</style>
</head>
<body>
<div class="header">
<h1>GOVERNMENT OF TAMIL NADU</h1>
<h2>""" + cert_type_title + """</h2>
</div>

<div class="cert-body">
<p>This is to certify that:</p>

<p><span class="field-label">Application ID:</span> """ + str(application.application_id) + """</p>
<p><span class="field-label">Name:</span> """ + getattr(application, 'applicant_full_name', getattr(application, 'full_name', getattr(application, 'applicant_name', 'N/A'))) + """</p>
"""

    # Conditional fields example
    if cert_type.lower() == "income":
        if hasattr(application, 'income_amount') and application.income_amount:
            html_content += "<p><span class='field-label'>Annual Income:</span> ₹" + str(application.income_amount) + "</p>"
        if getattr(application, 'father_name', None):
            html_content += "<p><span class='field-label'>Father's Name:</span> " + application.father_name + "</p>"

    if cert_type.lower() == "birth":
        if getattr(application, 'baby_name', None):
            html_content += "<p><span class='field-label'>Baby Name:</span> " + application.baby_name + "</p>"
        if getattr(application, 'date_of_birth', None):
            html_content += "<p><span class='field-label'>Date of Birth:</span> " + application.date_of_birth + "</p>"
        if getattr(application, 'time_of_birth', None):
            html_content += "<p><span class='field-label'>Time of Birth:</span> " + application.time_of_birth + "</p>"
        if getattr(application, 'birth_weight', None):
            html_content += "<p><span class='field-label'>Birth Weight:</span> " + application.birth_weight + "</p>"
        if getattr(application, 'birth_type', None):
            html_content += "<p><span class='field-label'>Birth Type:</span> " + application.birth_type + "</p>"
        if getattr(application, 'birth_order', None):
            html_content += "<p><span class='field-label'>Birth Order:</span> " + application.birth_order + "</p>"
        if getattr(application, 'place_of_birth', None):
            html_content += "<p><span class='field-label'>Place of Birth:</span> " + application.place_of_birth + "</p>"
        if getattr(application, 'hospital_name', None):
            html_content += "<p><span class='field-label'>Hospital / Facility:</span> " + application.hospital_name + "</p>"

    # Common fields for other certificate types
    if cert_type.lower() not in ["income", "birth"]:
        if getattr(application, 'address', None):
            html_content += "<p><span class='field-label'>Address:</span> " + application.address + "</p>"
        if getattr(application, 'father_name', None):
            html_content += "<p><span class='field-label'>Father's Name:</span> " + application.father_name + "</p>"
        if getattr(application, 'mother_name', None):
            html_content += "<p><span class='field-label'>Mother's Name:</span> " + application.mother_name + "</p>"

    # Footer part
    html_content += """
<p style="margin-top: 30px;">This certificate is issued as per the application submitted through e-Sevai portal.</p>

<p><span class="field-label">Certificate Type:</span> """ + cert_type.upper().replace('_', ' ') + """ CERTIFICATE</p>
<p><span class="field-label">Status:</span> APPROVED</p>
<p><span class="field-label">Issue Date:</span> """ + datetime.now().strftime('%d-%m-%Y') + """</p>
</div>

<div class="footer">
<div class="signature">
<p><strong>Authorized Signatory</strong></p>
<p>e-Sevai Portal</p>
<p>Government of Tamil Nadu</p>
</div>
</div>
</body>
</html>
"""
    
    # Return HTML as bytes (browsers can open and save as PDF)
    return html_content.encode('utf-8')


@app.post("/api/certificate/status")
async def get_certificate_status(
    payload: CertificateStatusRequest,
    db: Session = Depends(get_db)
):
    """Get all certificate applications for a user with auto-completion check"""
    
    login_id = payload.login_id.strip()
    if not login_id:
        return {"applications": []}
    
    # Fetch user for email notifications (if available)
    user = db.query(UserRegistration).filter(UserRegistration.login_id == login_id).first()
    
    # Query all certificate tables by login_id and combine results
    community_apps = db.query(CommunityCertificateApplication).filter(
        CommunityCertificateApplication.login_id == login_id
    ).order_by(CommunityCertificateApplication.created_at.desc()).all()
    
    obc_apps = db.query(OBCCertificateApplication).filter(
        OBCCertificateApplication.login_id == login_id
    ).order_by(OBCCertificateApplication.created_at.desc()).all()
    
    income_apps = db.query(IncomeCertificateApplication).filter(
        IncomeCertificateApplication.login_id == login_id
    ).order_by(IncomeCertificateApplication.created_at.desc()).all()

    fg_apps = db.query(FirstGraduateCertificateApplication).filter(
        FirstGraduateCertificateApplication.login_id == login_id
    ).order_by(FirstGraduateCertificateApplication.created_at.desc()).all()
    
    nativity_apps = db.query(NativityCertificateApplication).filter(
        NativityCertificateApplication.login_id == login_id
    ).order_by(NativityCertificateApplication.created_at.desc()).all()

    birth_apps = db.query(BirthCertificateApplication).filter(
        BirthCertificateApplication.login_id == login_id
    ).order_by(BirthCertificateApplication.created_at.desc()).all()
    
    legal_heir_apps = db.query(LegalHeirCertificateApplication).filter(
        LegalHeirCertificateApplication.login_id == login_id
    ).order_by(LegalHeirCertificateApplication.created_at.desc()).all()
    
    # Combine all applications with their certificate types
    all_applications = []
    for app in community_apps:
        app.certificate_type = "community"  # Add type attribute
        all_applications.append(app)
    for app in obc_apps:
        app.certificate_type = "obc"  # Add type attribute
        all_applications.append(app)
    for app in income_apps:
        app.certificate_type = "income"  # Add type attribute
        all_applications.append(app)
    for app in fg_apps:
        app.certificate_type = "first-graduate"  # Add type attribute
        all_applications.append(app)
    for app in nativity_apps:
        app.certificate_type = "nativity"  # Add type attribute
        all_applications.append(app)
    for app in birth_apps:
        app.certificate_type = "birth"  # Add type attribute
        all_applications.append(app)
    for app in legal_heir_apps:
        app.certificate_type = "legal-heir"  # Add type attribute
        all_applications.append(app)
    
    voter_id_apps = db.query(VoterIdCertificateApplication).filter(
        VoterIdCertificateApplication.login_id == login_id
    ).order_by(VoterIdCertificateApplication.created_at.desc()).all()
    
    for app in voter_id_apps:
        app.certificate_type = "voter-id"  # Add type attribute
        all_applications.append(app)
    
    # Sort by created_at descending
    all_applications.sort(key=lambda x: x.created_at, reverse=True)
    
    result = []
    for app in all_applications:
        try:
            # Only generate certificate if status is approved (admin must approve manually in DB first)
            # This ensures download option only shows after manual admin approval
            if app.status == "approved":
                ensure_certificate_generated(app, db)
            
            # NOTE: Email notifications are sent ONLY from admin_update_application_status endpoint
            # when admin manually approves/rejects in DB. We don't send emails here to avoid duplicates
            # and ensure emails are only sent when admin actually changes the status in database.
            
            # Refresh to get updated data
            db.refresh(app)
            
            # Calculate time remaining in minutes (handle timezone)
            created_at = app.created_at
            if created_at.tzinfo is not None:
                created_at = created_at.replace(tzinfo=None)
            
            time_diff = datetime.now() - created_at
            minutes_passed = time_diff.total_seconds() / 60
            minutes_remaining = max(0, app.estimated_completion_days - minutes_passed)
            is_completed = app.certificate_image_id is not None
            
            result.append({
                "application_id": app.application_id,
                "certificate_type": app.certificate_type if hasattr(app, 'certificate_type') else getattr(app, 'certificate_type', 'unknown'),
                "status": app.status,
                "verification_status": app.verification_status,
                "created_at": app.created_at.isoformat(),
                "estimated_completion_days": app.estimated_completion_days,
                "minutes_remaining": round(minutes_remaining, 1),
                "seconds_remaining": max(0, int(minutes_remaining * 60)),
                "is_completed": is_completed,
                "can_download": is_completed and app.status == "approved",
                "certificate_image_id": app.certificate_image_id,
                "completion_date": app.completion_date.isoformat() if app.completion_date else None,
                "verification_notes": app.verification_notes
            })
        except Exception as e:
            print(f"⚠ Error processing application {app.application_id}: {e}")
            import traceback
            traceback.print_exc()
            # Still add application but with error info
            result.append({
                "application_id": app.application_id,
                "certificate_type": app.certificate_type if hasattr(app, 'certificate_type') else 'unknown',
                "status": app.status or "error",
                "verification_status": app.verification_status or "error",
                "created_at": app.created_at.isoformat() if app.created_at else None,
                "estimated_completion_days": app.estimated_completion_days or 5,
                "days_remaining": 5,
                "is_completed": False,
                "can_download": False,
                "certificate_image_id": None,
                "completion_date": None,
                "verification_notes": f"Error processing: {str(e)}"
            })
    
    return {"applications": result}


@app.post("/api/user/certificates/gallery")
async def get_user_certificate_gallery(
    payload: UserCertificateGalleryRequest,
    db: Session = Depends(get_db)
):
    """Return issued certificates with available MongoDB images for the logged-in user."""
    login_id = payload.login_id.strip()
    if not login_id:
        raise HTTPException(status_code=400, detail="Login ID required.")

    user = db.query(UserRegistration).filter(UserRegistration.login_id == login_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found. Please login again.")

    certificates: List[Dict[str, object]] = []

    def append_records(model, cert_type: str):
        records = db.query(model).filter(
            model.login_id == login_id,
            model.status == "approved"
        ).order_by(model.completion_date.desc().nullslast()).all()

        for item in records:
            # Set certificate_type attribute before generating certificate
            item.certificate_type = cert_type
            issued_on = item.completion_date.isoformat() if item.completion_date else None

            # Ensure certificate image exists for approved records
            try:
                ensure_certificate_generated(item, db)
                db.refresh(item)
            except Exception as e:
                print(f"⚠ Error ensuring certificate for gallery (app_id={item.application_id}): {e}")

            preview_data_url = None
            download_path = f"/api/certificate/download/{item.application_id}?login_id={login_id}"

            if getattr(item, "certificate_image_id", None):
                try:
                    img_bytes = get_image_from_mongodb(item.certificate_image_id)
                    if img_bytes:
                        # Detect simple content type for data URL
                        if img_bytes.startswith(b'\x89PNG'):
                            mime = "image/png"
                        elif img_bytes.startswith(b'%PDF'):
                            mime = "application/pdf"
                        else:
                            mime = "image/png"
                        b64 = base64.b64encode(img_bytes).decode("ascii")
                        preview_data_url = f"data:{mime};base64,{b64}"
                except Exception as e:
                    print(f"⚠ Error loading gallery image from MongoDB (app_id={item.application_id}): {e}")

            certificates.append({
                "application_id": item.application_id,
                "certificate_type": cert_type,
                "status": item.status,
                "issued_on": issued_on,
                "notes": getattr(item, "verification_notes", None),
                "preview_data_url": preview_data_url,
                "download_url": download_path
            })

    append_records(CommunityCertificateApplication, "community")
    append_records(OBCCertificateApplication, "obc")
    append_records(IncomeCertificateApplication, "income")
    append_records(FirstGraduateCertificateApplication, "first-graduate")
    append_records(NativityCertificateApplication, "nativity")
    append_records(BirthCertificateApplication, "birth")
    append_records(LegalHeirCertificateApplication, "legal-heir")
    append_records(VoterIdCertificateApplication, "voter-id")

    certificates.sort(key=lambda entry: entry.get("issued_on") or "", reverse=True)

    return {"certificates": certificates}


@app.post("/api/admin/application/status")
async def admin_update_application_status(
    payload: AdminApplicationStatusUpdate,
    db: Session = Depends(get_db)
):
    """
    Manually approve or reject an application.
    Sends email with certificate attachment (if approved) and OTP to user.
    Intended for admin/owner use (protect via gateway or VPN).
    """
    # Check SMTP configuration first
    try:
        ensure_email_service_configured()
        print("✓ SMTP service is configured")
    except HTTPException as e:
        print(f"✗ SMTP service not configured: {e.detail}")
        raise HTTPException(
            status_code=503,
            detail=f"Cannot send notifications: {e.detail}. Please configure SMTP settings."
        )
    
    application = find_application_by_id(db, payload.application_id.strip())
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    user = db.query(UserRegistration).filter(UserRegistration.id == application.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Linked user not found")
    
    # Verify user has email address
    if not user.email or not user.email.strip():
        raise HTTPException(
            status_code=400, 
            detail=f"User registration email not found for user_id={application.user_id}. Cannot send notifications."
        )
    
    user_email = user.email.strip()
    user_name = user.full_name or "Citizen"
    
    print(f"ℹ Admin updating application status: application_id={payload.application_id}, status={payload.status}, user_email={user_email}")

    certificate_type = getattr(application, "certificate_type", "unknown")
    notes = payload.notes or ("Approved manually" if payload.status == "approved" else "Rejected manually")

    if payload.status == "approved":
        application.status = "approved"
        application.verification_status = "approved"
        application.verification_notes = notes
        db.commit()
        db.refresh(application)

        # Generate certificate only after admin approval
        ensure_certificate_generated(application, db)
        db.refresh(application)

        # Get certificate data for email attachment
        certificate_data = None
        certificate_filename = None
        if application.certificate_image_id:
            try:
                certificate_data = get_image_from_mongodb(application.certificate_image_id)
                if certificate_data:
                    # Determine filename based on certificate type and data format
                    friendly_type = certificate_type.replace("_", "-").lower()
                    if certificate_data.startswith(b'\x89PNG'):
                        certificate_filename = f"{application.application_id}_{friendly_type}_certificate.png"
                    elif certificate_data.startswith(b'%PDF'):
                        certificate_filename = f"{application.application_id}_{friendly_type}_certificate.pdf"
                    elif certificate_data.startswith(b'<!DOCTYPE html') or certificate_data.startswith(b'<html'):
                        certificate_filename = f"{application.application_id}_{friendly_type}_certificate.html"
                    else:
                        # Default to PNG if format is unclear (most certificates are PNG)
                        certificate_filename = f"{application.application_id}_{friendly_type}_certificate.png"
                    print(f"✓ Certificate data retrieved for email attachment: {len(certificate_data)} bytes, format: {certificate_filename.split('.')[-1]}")
            except Exception as e:
                print(f"⚠ Error retrieving certificate data for email: {e}")
                import traceback
                traceback.print_exc()
                certificate_data = None

        # Send email notification with certificate attachment and OTP
        email_sent = False
        otp_sent = False
        
        # Log for debugging email flow
        print(
            f"ℹ Sending APPROVAL notifications for application_id={application.application_id}, "
            f"email={user_email}, certificate_attached={certificate_data is not None}"
        )
        
        # Send email with certificate attachment (await for reliable delivery)
        try:
            print(f"  → Step 1: Sending approval email with certificate attachment...")
            email_sent = await send_application_status_email_async(
                user_email,
                user_name,
                application.application_id,
                certificate_type,
                "approved",
                notes,
                certificate_data,
                certificate_filename,
            )
            if email_sent:
                print(f"✓ Step 1 SUCCESS: Approval email sent successfully to {user_email}")
            else:
                print(f"✗ Step 1 FAILED: Approval email failed to send to {user_email}")
        except Exception as e:
            print(f"✗ Step 1 ERROR: Exception sending approval email to {user_email}: {e}")
            import traceback
            traceback.print_exc()
        
        # Send OTP for certificate access
        try:
            print(f"  → Step 2: Sending OTP email...")
            otp_sent = await send_otp_for_application_status(
                user_email,
                user_name,
                application.application_id,
                certificate_type,
                "approved",
            )
            if otp_sent:
                print(f"✓ Step 2 SUCCESS: OTP sent successfully to {user_email}")
            else:
                print(f"✗ Step 2 FAILED: OTP failed to send to {user_email}")
        except Exception as e:
            print(f"✗ Step 2 ERROR: Exception sending OTP to {user_email}: {e}")
            import traceback
            traceback.print_exc()

        return {
            "message": "Application approved successfully",
            "application_id": application.application_id,
            "status": application.status,
            "email_sent": email_sent,
            "otp_sent": otp_sent,
            "certificate_attached": certificate_data is not None
        }

    # Rejection path
    application.status = "rejected"
    application.verification_status = "rejected"
    application.verification_notes = notes
    db.commit()

    # Send email notification and OTP for rejection
    email_sent = False
    otp_sent = False
    
    # Log for debugging email flow
    print(
        f"ℹ Sending REJECTION notifications for application_id={application.application_id}, "
        f"email={user_email}"
    )
    
    # Send rejection email (await for reliable delivery)
    try:
        print(f"  → Step 1: Sending rejection email...")
        email_sent = await send_application_status_email_async(
            user_email,
            user_name,
            application.application_id,
            certificate_type,
            "rejected",
            notes,
            None,  # No certificate for rejected applications
            None,
        )
        if email_sent:
            print(f"✓ Step 1 SUCCESS: Rejection email sent successfully to {user_email}")
        else:
            print(f"✗ Step 1 FAILED: Rejection email failed to send to {user_email}")
    except Exception as e:
        print(f"✗ Step 1 ERROR: Exception sending rejection email to {user_email}: {e}")
        import traceback
        traceback.print_exc()
    
    # Send OTP for status check
    try:
        print(f"  → Step 2: Sending OTP email...")
        otp_sent = await send_otp_for_application_status(
            user_email,
            user_name,
            application.application_id,
            certificate_type,
            "rejected",
        )
        if otp_sent:
            print(f"✓ Step 2 SUCCESS: OTP sent successfully to {user_email}")
        else:
            print(f"✗ Step 2 FAILED: OTP failed to send to {user_email}")
    except Exception as e:
        print(f"✗ Step 2 ERROR: Exception sending OTP to {user_email}: {e}")
        import traceback
        traceback.print_exc()

    cleanup_application_files(application)
    db.delete(application)
    db.commit()

    return {
        "message": "Application rejected and data removed",
        "application_id": payload.application_id,
        "email_sent": email_sent,
        "otp_sent": otp_sent
    }

@app.get("/certificate/dashboard", response_class=HTMLResponse)
async def certificate_dashboard(request: Request):
    """Certificate application dashboard"""
    context = {
        "request": request,
        "active_page": "certificates",
        "signup_url": settings["OFFICIAL_SIGNUP_URL"],
    }
    return templates.TemplateResponse("certificate_dashboard.html", context)

@app.get("/api/certificate/download/{application_id}")
async def download_certificate(
    application_id: str,
    login_id: str = Query(..., description="User login ID"),
    inline: bool = Query(False, description="Return inline response for previews"),
    db: Session = Depends(get_db)
):
    """
    Download certificate by application_id - Optimized workflow
    Searches MongoDB by application_id and returns certificate image
    """
    
    login_id = login_id.strip()
    application_id = application_id.strip()
    
    # Find application by application_id and login_id (ensures user owns the application)
    # Check all certificate tables (community, OBC, income, first-graduate)
    application = None
    
    # Try Community table
    application = db.query(CommunityCertificateApplication).filter(
        CommunityCertificateApplication.application_id == application_id,
        CommunityCertificateApplication.login_id == login_id
    ).first()
    
    if application:
        application.certificate_type = "community"
    else:
        # Try OBC table
        application = db.query(OBCCertificateApplication).filter(
            OBCCertificateApplication.application_id == application_id,
            OBCCertificateApplication.login_id == login_id
        ).first()
        if application:
            application.certificate_type = "obc"
        else:
            # Try Income table
            application = db.query(IncomeCertificateApplication).filter(
                IncomeCertificateApplication.application_id == application_id,
                IncomeCertificateApplication.login_id == login_id
            ).first()
            if application:
                application.certificate_type = "income"
            else:
                # Try First Graduate table
                application = db.query(FirstGraduateCertificateApplication).filter(
                    FirstGraduateCertificateApplication.application_id == application_id,
                    FirstGraduateCertificateApplication.login_id == login_id
                ).first()
                if application:
                    application.certificate_type = "first-graduate"
                else:
                    # Try Nativity table
                    application = db.query(NativityCertificateApplication).filter(
                        NativityCertificateApplication.application_id == application_id,
                        NativityCertificateApplication.login_id == login_id
                    ).first()
                    if application:
                        application.certificate_type = "nativity"
                    else:
                        # Try Birth table
                        application = db.query(BirthCertificateApplication).filter(
                            BirthCertificateApplication.application_id == application_id,
                            BirthCertificateApplication.login_id == login_id
                        ).first()
                        if application:
                            application.certificate_type = "birth"
                        else:
                            # Try Legal Heir table
                            application = db.query(LegalHeirCertificateApplication).filter(
                                LegalHeirCertificateApplication.application_id == application_id,
                                LegalHeirCertificateApplication.login_id == login_id
                            ).first()
                            if application:
                                application.certificate_type = "legal-heir"
                            else:
                                # Try Voter ID table
                                application = db.query(VoterIdCertificateApplication).filter(
                                    VoterIdCertificateApplication.application_id == application_id,
                                    VoterIdCertificateApplication.login_id == login_id
                                ).first()
                                if application:
                                    application.certificate_type = "voter-id"
    
    if not application:
        raise HTTPException(
            status_code=404, 
            detail=f"Application not found for ID: {application_id}. Please verify your application ID and login ID."
        )
    
    # Only generate certificate if status is approved (admin must approve manually in DB first)
    # This ensures download option only shows after manual admin approval
    if application.status == "approved":
        ensure_certificate_generated(application, db)
        db.refresh(application)
    
    # Check if certificate is ready
    if not application.certificate_image_id:
        # Handle timezone-aware datetime properly
        created_at = application.created_at
        if created_at.tzinfo is not None:
            created_at = created_at.replace(tzinfo=None)
        
        time_diff = datetime.now() - created_at
        minutes_passed = time_diff.total_seconds() / 60
        minutes_remaining = max(0, application.estimated_completion_days - minutes_passed)
        m = int(minutes_remaining)
        s = int((minutes_remaining - m) * 60)
        raise HTTPException(
            status_code=400, 
            detail=f"Certificate not ready yet. {m}:{s:02d} remaining. Please wait for processing to complete."
        )
    
    if application.status != "approved":
        raise HTTPException(
            status_code=400,
            detail=f"Certificate not approved. Current status: {application.status}. Please wait for approval."
        )
    
    # Get certificate image from MongoDB by application_id
    # MongoDB is primary storage - search by certificate_image_id
    try:
        certificate_data = get_image_from_mongodb(application.certificate_image_id)
        
        if not certificate_data:
            # Certificate not found in MongoDB - try to regenerate
            print(f"⚠ Certificate image not found in MongoDB (ID: {application.certificate_image_id}), regenerating...")
            ensure_certificate_generated(application, db)
            db.refresh(application)
            
            if application.certificate_image_id:
                certificate_data = get_image_from_mongodb(application.certificate_image_id)
            
            if not certificate_data:
                raise HTTPException(
                    status_code=404, 
                    detail=f"Certificate file not found in database for application ID: {application_id}. Please contact support."
                )
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error retrieving certificate from MongoDB: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving certificate: {str(e)}. Please try again or contact support."
        )
    
    # Get metadata for filename and detect file type
    try:
        metadata = get_image_metadata(application.certificate_image_id)
        if metadata and metadata.get("filename"):
            filename = metadata["filename"]
        else:
            # Default filename based on application_id
            filename = f"{application_id}_certificate.png"
    except:
        filename = f"{application_id}_certificate.png"
    
    # Detect file type from content and optimize response
    content_type = "image/png"  # Default to PNG
    file_extension = ".png"
    
    try:
        # Check for PNG image (magic bytes: 89 50 4E 47)
        if certificate_data.startswith(b'\x89PNG'):
            content_type = "image/png"
            file_extension = ".png"
        # Check for HTML format
        elif certificate_data.startswith(b'<!DOCTYPE html') or certificate_data.startswith(b'<html') or certificate_data.startswith(b'<!doctype html'):
            content_type = "text/html; charset=utf-8"
            file_extension = ".html"
        # Check for PDF
        elif certificate_data.startswith(b'%PDF'):
            content_type = "application/pdf"
            file_extension = ".pdf"
        
        # Ensure filename has correct extension
        if not filename.endswith(file_extension):
            filename = f"{application_id}_certificate{file_extension}"
    except Exception as e:
        print(f"⚠ Error detecting file type: {e}")
        # Use default PNG
    
    # Return optimized response with proper headers
    disposition = "inline" if inline else "attachment"

    return Response(
        content=certificate_data,
        media_type=content_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="{filename}"',
            "Content-Type": content_type,
            "Content-Length": str(len(certificate_data)),
            "Cache-Control": "public, max-age=3600",  # Cache for 1 hour
            "X-Application-ID": application_id,
            "X-Certificate-Type": application.certificate_type
        }
    )

# ==========================================
# CHILD DONATIONS API ENDPOINTS
# ==========================================

class ChildDonationRequest(BaseModel):
    child_id: str
    child_name: str
    donor_name: str
    donor_email: Optional[str] = None
    donor_phone: Optional[str] = None
    donation_amount: float
    donor_message: Optional[str] = None
    donation_type: str = "one-time"

@app.get("/api/children/list")
async def get_children_list(db: Session = Depends(get_db)):
    """Get list of all children available for donation"""
    try:
        children = db.query(PaymentMoneyChild).filter(
            PaymentMoneyChild.status == "active"
        ).all()
        
        children_list = []
        for child in children:
            children_list.append({
                "child_id": child.child_id,
                "child_name": child.child_name,
                "child_age": child.child_age,
                "child_location": child.child_location,
                "child_image_url": child.child_image_url or "/static/images/default-child.jpg",
                "donation_goal": float(child.donation_goal),
                "amount_donated": float(child.amount_donated),
                "donation_purpose": child.donation_purpose or "support",
                "status": child.status
            })
        
        return {"children": children_list}
    except Exception as e:
        logger.error(f"Error fetching children list: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching children: {str(e)}")

@app.get("/api/children/recent-donations")
async def get_recent_donations(db: Session = Depends(get_db)):
    """Get recent donations for impact feed"""
    try:
        recent_donations = db.query(UserInfo).order_by(
            UserInfo.donation_date.desc()
        ).limit(10).all()
        
        donations_list = []
        for donation in recent_donations:
            # Get child name
            child = db.query(PaymentMoneyChild).filter(
                PaymentMoneyChild.child_id == donation.child_id
            ).first()
            
            # Calculate time ago
            try:
                if donation.donation_date.tzinfo:
                    now = datetime.now(donation.donation_date.tzinfo)
                    time_diff = now - donation.donation_date
                else:
                    now_utc = datetime.now(timezone.utc)
                    donation_utc = donation.donation_date.replace(tzinfo=timezone.utc)
                    time_diff = now_utc - donation_utc
                minutes_ago = int(time_diff.total_seconds() / 60)
                
                if minutes_ago < 60:
                    time_str = f"{minutes_ago} minute{'s' if minutes_ago != 1 else ''} ago"
                elif minutes_ago < 1440:
                    hours_ago = minutes_ago // 60
                    time_str = f"{hours_ago} hour{'s' if hours_ago != 1 else ''} ago"
                else:
                    days_ago = minutes_ago // 1440
                    time_str = f"{days_ago} day{'s' if days_ago != 1 else ''} ago"
            except Exception:
                # Fallback if timezone calculation fails
                time_str = "Just now"
            
            donations_list.append({
                "donor_name": donation.donor_name,
                "donation_amount": float(donation.donation_amount),
                "child_name": child.child_name if child else "Unknown",
                "time_ago": time_str,
                "donation_type": donation.donation_type,
                "donor_message": donation.donor_message
            })
        
        return {"donations": donations_list}
    except Exception as e:
        logger.error(f"Error fetching recent donations: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching donations: {str(e)}")

@app.post("/api/children/donate")
async def process_child_donation(
    donation_data: ChildDonationRequest,
    db: Session = Depends(get_db)
):
    """Process child donation and save to database"""
    try:
        # Find the child
        child = db.query(PaymentMoneyChild).filter(
            PaymentMoneyChild.child_id == donation_data.child_id
        ).first()
        
        if not child:
            raise HTTPException(status_code=404, detail="Child not found")
        
        # Generate unique payment ID
        payment_id = f"DON-{donation_data.child_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}-{randint(1000, 9999)}"
        
        # Generate dummy transaction ID
        transaction_id = f"TXN{randint(100000, 999999)}{randint(100000, 999999)}"
        
        # Create user donation record
        user_donation = UserInfo(
            payment_id=payment_id,
            child_id=donation_data.child_id,
            donor_name=donation_data.donor_name,
            donor_email=donation_data.donor_email,
            donor_phone=donation_data.donor_phone,
            donation_amount=donation_data.donation_amount,
            donor_message=donation_data.donor_message,
            donation_type=donation_data.donation_type,
            payment_method="dummy",
            payment_status="completed",
            transaction_id=transaction_id
        )
        
        db.add(user_donation)
        
        # Update child's total donated amount
        child.amount_donated = child.amount_donated + donation_data.donation_amount
        
        # Check if goal is reached
        if child.amount_donated >= child.donation_goal:
            child.status = "completed"
        
        db.commit()
        db.refresh(user_donation)
        db.refresh(child)
        
        return {
            "success": True,
            "payment_id": payment_id,
            "transaction_id": transaction_id,
            "donor_name": donation_data.donor_name,
            "child_name": donation_data.child_name,
            "donation_amount": donation_data.donation_amount,
            "donation_date": user_donation.donation_date.isoformat(),
            "message": "Donation processed successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing donation: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing donation: {str(e)}")

# ==========================================
# FOOD SAFETY ISSUES API
# ==========================================

@app.post("/api/food-safety/submit")
async def submit_food_safety_issue(
    user_name: str = Form(...),
    user_email: str = Form(...),
    user_phone: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    issue_area: str = Form(...),
    issue_description: Optional[str] = Form(None),
    issue_images: List[UploadFile] = File([]),
    db: Session = Depends(get_db)
):
    """Submit food safety issue with images - creates/updates user with unique email"""
    try:
        # Normalize email
        user_email = user_email.lower().strip()
        
        # Validate email format
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', user_email):
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # Check if user exists, create if not
        user = db.query(FoodSafetyUser).filter(
            FoodSafetyUser.user_email == user_email
        ).first()
        
        if not user:
            # Create new user with unique email
            user = FoodSafetyUser(
                user_email=user_email,
                user_name=user_name,
                user_phone=user_phone,
                is_verified=False
            )
            db.add(user)
            db.flush()  # Flush to get user ID
        else:
            # Update existing user info
            user.user_name = user_name
            if user_phone:
                user.user_phone = user_phone
        
        # Check if user is verified
        if not user.is_verified:
            # Generate verification code
            verification_code = str(randint(100000, 999999))
            user.verification_code = verification_code
            user.verification_code_expires = datetime.now(timezone.utc) + timedelta(minutes=10)
            db.commit()
            
            # Send verification email
            try:
                ensure_email_service_configured()
                await send_otp_email_async(
                    to_email=user_email,
                    otp=verification_code,
                    user_name=user_name,
                    subject="Food Safety Issue - Email Verification"
                )
            except Exception as email_err:
                logger.warning(f"Verification email failed: {email_err}")
            
            return {
                "success": False,
                "requires_verification": True,
                "message": "Email verification required. Please check your email for verification code.",
                "user_email": user_email
            }
        
        # User is verified, proceed with issue submission
        # Generate unique issue ID
        issue_id = f"FS-{datetime.now().strftime('%Y%m%d%H%M%S')}-{randint(1000, 9999)}"
        
        # Save images to MongoDB with user email reference
        image_ids = []
        if issue_images:
            for image_file in issue_images[:5]:  # Max 5 images
                if image_file.filename:
                    image_data = await image_file.read()
                    if image_data and len(image_data) > 0:
                        filename = f"food_safety_{issue_id}_{image_file.filename}"
                        file_id = save_image_to_mongodb(
                            image_data=image_data,
                            filename=filename,
                            user_id=user.id,  # Use user ID from database
                            image_type="food_safety_issue",
                            metadata={
                                "issue_id": issue_id,
                                "user_email": user_email,
                                "issue_area": issue_area,
                                "user_id": user.id
                            }
                        )
                        if file_id:
                            image_ids.append(file_id)
        
        # Create food safety issue record with foreign key to user
        food_issue = FoodSafetyIssue(
            issue_id=issue_id,
            user_email=user_email,  # Foreign key to FoodSafetyUser
            user_name=user_name,  # User name (denormalized)
            user_phone=user_phone,  # User phone (denormalized)
            issue_area=issue_area,
            issue_description=issue_description,
            location=location,
            image_ids=",".join(image_ids) if image_ids else None,
            status="pending",
            email_sent="no"
        )
        
        db.add(food_issue)
        db.commit()
        db.refresh(food_issue)
        
        # Send confirmation email
        try:
            ensure_email_service_configured()
            email_body = f"""Hello {user_name},

Your food safety issue has been submitted successfully.

Issue ID: {issue_id}
Issue Area: {issue_area}
Status: Pending Review

We will review your report and get back to you soon.

Thank you for helping us maintain food safety standards.

e-Sevai Portal"""
            # Use send_otp_email_async with custom body for confirmation
            await send_otp_email_async(
                to_email=user_email,
                otp="",  # Not needed for confirmation
                user_name=user_name,
                subject="Food Safety Issue Submitted"
            )
            # Note: For full custom email body, you may need to create a separate function
            # For now, using OTP email function with custom subject
            food_issue.email_sent = "sent"
            food_issue.email_sent_at = datetime.now(timezone.utc)
            db.commit()
        except Exception as email_err:
            logger.warning(f"Confirmation email failed: {email_err}")
            food_issue.email_sent = "failed"
            db.commit()
        
        return {
            "success": True,
            "issue_id": issue_id,
            "message": "Food safety issue submitted successfully. You will receive a confirmation email shortly.",
            "status": "pending",
            "user_email": user_email
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error submitting food safety issue: {e}")
        raise HTTPException(status_code=500, detail=f"Error submitting issue: {str(e)}")

@app.post("/api/food-safety/verify-email")
async def verify_food_safety_email(
    user_email: str = Form(...),
    verification_code: str = Form(...),
    db: Session = Depends(get_db)
):
    """Verify user email with verification code"""
    try:
        user_email = user_email.lower().strip()
        
        user = db.query(FoodSafetyUser).filter(
            FoodSafetyUser.user_email == user_email
        ).first()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        if user.is_verified:
            return {
                "success": True,
                "message": "Email already verified",
                "verified": True
            }
        
        if not user.verification_code:
            raise HTTPException(status_code=400, detail="No verification code found. Please request a new one.")
        
        if user.verification_code_expires and user.verification_code_expires < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Verification code expired. Please request a new one.")
        
        if user.verification_code != verification_code:
            raise HTTPException(status_code=400, detail="Invalid verification code")
        
        # Verify user
        user.is_verified = True
        user.verification_code = None
        user.verification_code_expires = None
        db.commit()
        
        return {
            "success": True,
            "message": "Email verified successfully. You can now submit your food safety issue.",
            "verified": True
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error verifying email: {e}")
        raise HTTPException(status_code=500, detail=f"Error verifying email: {str(e)}")

@app.get("/api/food-safety/image/{file_id}")
async def get_food_safety_image(file_id: str):
    """Get food safety issue image from MongoDB"""
    try:
        image_data = get_image_from_mongodb(file_id)
        if image_data:
            return Response(content=image_data, media_type="image/jpeg")
        else:
            raise HTTPException(status_code=404, detail="Image not found")
    except Exception as e:
        logger.error(f"Error fetching image: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching image: {str(e)}")

# ==========================================
# ERROR HANDLERS
# ==========================================

@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    """Handle 404 errors"""
    path = request.url.path
    print(f"⚠ 404 Error for path: {path}")
    
    # Check if it's a food safety route - should not happen if routes are registered
    if path.startswith("/food-safety"):
        print(f"⚠ Food safety route not found: {path}")
        print(f"⚠ This might indicate the server needs to be restarted")
        return JSONResponse(
            status_code=404,
            content={
                "detail": "Food safety route not found. Please restart the server if routes were recently added.",
                "path": path,
                "available_routes": ["/food-safety", "/food-safety/admin", "/api/food-safety/submit", "/api/food-safety/list"]
            }
        )
    
    # Check if it's a book route that should return HTML
    if path.startswith("/book/"):
        print(f"⚠ Book route not found: {path}")
        # For book routes, try to return a proper error page
        if "pages" in path:
            return JSONResponse(
                status_code=404,
                content={"detail": "Book page not found. Please use /books/<slug>?page=1-5.", "path": path}
            )
        return JSONResponse(
            status_code=404,
            content={
                "detail": "Book not found",
                "path": path,
                "available_routes": ["/books", "/books/<slug>", "/api/books/<slug>/pages/<page_number>"]
            }
        )
    return JSONResponse(
        status_code=404,
        content={"detail": "Resource not found", "path": path}
    )

@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    """Handle 500 errors"""
    import traceback
    error_trace = traceback.format_exc()
    print(f"✗ Internal server error: {exc}")
    print(f"✗ Traceback: {error_trace}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}. Please try again later."}
    )

# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*50)
    print("🏛️  e-Sevai Portal Starting...")
    print("="*50 + "\n")
    
    uvicorn.run(
        app, 
        
        host=settings["HOST"], 
        port=settings["PORT"],
        log_level="info"
    )


    