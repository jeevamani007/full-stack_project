# Database Architecture & Backend Logic - Complete Summary

## Table of Contents
1. [System Overview](#system-overview)
2. [Database Architecture](#database-architecture)
3. [Data Storage Flow](#data-storage-flow)
4. [Backend API Endpoints](#backend-api-endpoints)
5. [Database Connection Strategy](#database-connection-strategy)
6. [Complete Data Flow Example](#complete-data-flow-example)
7. [Code Structure Summary](#code-structure-summary)

---

## System Overview

The e-Sevai application uses a **hybrid database architecture** combining:
- **PostgreSQL**: Primary relational database for structured data (users, applications, metadata)
- **MongoDB**: Document database with GridFS for binary file storage (images, certificates, Aadhaar documents)

### Key Features
- User registration and authentication
- Community Certificate application workflow
- Aadhaar document upload and storage
- Automatic certificate generation (3 minutes)
- Certificate download functionality
- User-based application tracking

---

## Database Architecture

### PostgreSQL Database (Primary)

#### Table 1: `user_registrations`
Stores user account information.

**Schema:**
```python
class UserRegistration(Base):
    id                      # Primary key (Integer, auto-increment)
    registration_id         # Unique registration ID (String, unique)
    full_name              # User's full name (String)
    district               # District name (String)
    taluk                  # Taluk name (String)
    email                  # Email address (String, optional)
    mobile_number          # Mobile number (String, unique, 10 digits)
    aadhar_no             # Aadhaar number (String, unique, 12 digits)
    login_id              # Login identifier (String, unique)
    password              # Hashed password (String, bcrypt)
    is_verified           # Verification status (Boolean)
    created_at            # Timestamp (DateTime, timezone-aware)
    updated_at            # Last update timestamp (DateTime, timezone-aware)
    
    # Relationship
    certificate_applications  # One-to-many relationship with CertificateApplication
```

**Purpose:** User account management, authentication, and profile data.

---

#### Table 2: `certificate_applications`
Stores certificate application records and links to MongoDB files.

**Schema:**
```python
class CertificateApplication(Base):
    id                      # Primary key (Integer, auto-increment)
    application_id          # Unique application ID (String, unique, indexed)
    user_id                 # Foreign key → user_registrations.id (Integer, indexed)
    login_id                # User login ID (String, indexed)
    certificate_type        # Type: 'community', 'income', etc. (String)
    
    # Form Data
    applicant_name          # Applicant's name (String)
    date_of_birth          # Date of birth (String)
    gender                 # Gender (String)
    address                # Address (Text)
    father_name            # Father's name (String, optional)
    mother_name            # Mother's name (String, optional)
    
    # Aadhaar Document Storage
    aadhar_file_path       # Local filesystem path (String)
    aadhar_mongo_id        # MongoDB GridFS file_id (String, indexed) ← LINKS TO MONGODB
    aadhar_name            # Extracted from Aadhaar (String, optional)
    aadhar_dob             # Extracted from Aadhaar (String, optional)
    aadhar_gender          # Extracted from Aadhaar (String, optional)
    
    # Verification & Status
    verification_status    # 'pending', 'verified', 'rejected' (String)
    verification_notes     # Verification notes (Text, optional)
    status                 # 'pending', 'processing', 'approved', 'rejected' (String)
    estimated_completion_days  # Completion time in minutes (Integer)
    
    # Certificate Storage
    certificate_image_id   # MongoDB GridFS file_id (String, indexed) ← LINKS TO MONGODB
    completion_date        # When certificate is ready (DateTime, timezone-aware)
    
    # Timestamps
    created_at             # Application timestamp (DateTime, timezone-aware)
    updated_at             # Last update timestamp (DateTime, timezone-aware)
    
    # Relationship
    user                   # Many-to-one relationship with UserRegistration
```

**Purpose:** Track certificate applications, store metadata, and link to MongoDB files.

---

### MongoDB Database (File Storage)

#### GridFS Collection: `images`
Stores binary files (Aadhaar documents, certificates) using GridFS for efficient handling of large files.

**Structure:**
```javascript
{
    _id: ObjectId("..."),           // MongoDB file_id (used as reference in PostgreSQL)
    filename: "APP-001234_aadhar.pdf",
    chunkSize: 261120,
    length: 245678,
    uploadDate: ISODate("2024-01-01T10:00:00Z"),
    metadata: {
        user_id: 5,                 // Links to PostgreSQL user_registrations.id
        application_id: "APP-001234", // Links to PostgreSQL certificate_applications.application_id
        login_id: "user123",         // For easy lookup
        image_type: "aadhar",        // 'aadhar', 'certificate', 'registration'
        certificate_type: "community",
        generated_date: "2024-01-01T10:03:00Z"  // For certificates
    }
}
```

**Purpose:** Store binary files (images, PDFs) with metadata linking back to PostgreSQL records.

---

## Data Storage Flow

### 1. User Registration Flow

```
User Fills Registration Form
    ↓
Frontend: POST /api/register
    ↓
Backend Validation:
    - Check duplicate mobile_number
    - Check duplicate aadhar_no
    - Check duplicate login_id
    ↓
PostgreSQL: Insert into user_registrations
    - Generate unique registration_id
    - Hash password with bcrypt
    - Store all user data
    ↓
Return: Registration ID & Success Message
```

**Database Operations:**
- **PostgreSQL Only**: All user data stored in `user_registrations` table
- **No MongoDB**: Registration doesn't store files (unless profile image added later)

---

### 2. Certificate Application Flow

```
User Uploads Aadhaar + Form Data
    ↓
Frontend: POST /api/certificate/apply
    - FormData with: name, DOB, gender, address, etc.
    - File: Aadhaar PDF/Image
    ↓
Backend Processing:
    Step 1: Validate login_id → Find user in PostgreSQL
    Step 2: Check duplicate applications (one pending per user)
    Step 3: Generate unique application_id (APP-XXXXXX)
    Step 4: Validate Aadhaar file (size, format)
    ↓
File Storage (3 locations):
    Location 1: Local Filesystem
        - Path: uploads/aadhar/{application_id}.pdf
        - Purpose: Backup/redundancy
    
    Location 2: MongoDB GridFS
        - Save via save_image_to_mongodb()
        - Store with metadata: {user_id, application_id, login_id, image_type: 'aadhar'}
        - Get MongoDB file_id (ObjectId string)
        - Purpose: Primary storage, scalable, queryable
    
    Location 3: PostgreSQL
        - Store application record with:
          * aadhar_file_path (local path)
          * aadhar_mongo_id (MongoDB file_id) ← CONNECTION POINT
        - Purpose: Metadata, linking, querying
    ↓
PostgreSQL: Insert into certificate_applications
    - application_id (unique)
    - user_id (FK to user_registrations)
    - login_id (for easy querying)
    - All form fields
    - aadhar_file_path (local path)
    - aadhar_mongo_id (MongoDB file_id) ← LINKS TO MONGODB
    - status: 'pending'
    - estimated_completion_days: 3 (minutes)
    - completion_date: now() + 3 minutes
    ↓
Return: Application ID, Status, Completion Time
```

**Database Connections:**
- **PostgreSQL** ← `user_id` (FK) → Links to `user_registrations`
- **PostgreSQL** ← `aadhar_mongo_id` → Links to **MongoDB GridFS file_id**
- **MongoDB** ← `metadata.user_id` → Links to **PostgreSQL user_registrations.id**
- **MongoDB** ← `metadata.application_id` → Links to **PostgreSQL certificate_applications.application_id**

---

### 3. Certificate Generation Flow (After 3 Minutes)

```
System Checks: check_and_generate_certificate()
    ↓
Check Time: created_at + 3 minutes >= now()
    ↓
If Ready:
    Step 1: Update Status
        - status → 'approved'
        - verification_status → 'verified'
    
    Step 2: Generate Certificate
        - generate_certificate_image() → HTML/PDF bytes
    
    Step 3: Save Certificate to MongoDB
        - save_image_to_mongodb()
        - Metadata: {user_id, application_id, image_type: 'certificate'}
        - Get MongoDB file_id
    
    Step 4: Update PostgreSQL
        - certificate_image_id = MongoDB file_id ← CONNECTION POINT
        - completion_date = now()
        - Commit transaction
    ↓
Certificate Ready for Download
```

**Database Connections:**
- **PostgreSQL** ← `certificate_image_id` → Links to **MongoDB GridFS file_id**
- **MongoDB** ← `metadata.user_id` → Links to **PostgreSQL user_registrations.id**

---

### 4. Certificate Download Flow

```
User Clicks Download Button
    ↓
Frontend: GET /api/certificate/download/{application_id}?login_id={login_id}
    ↓
Backend Validation:
    Step 1: Query PostgreSQL
        - WHERE application_id = {id} AND login_id = {login_id}
        - Verify user owns the application
    
    Step 2: Check Status
        - status must be 'approved'
        - certificate_image_id must exist
    
    Step 3: Get Certificate from MongoDB
        - Use certificate_image_id from PostgreSQL
        - Query MongoDB GridFS: get_image_from_mongodb(file_id)
        - Retrieve certificate bytes
    
    Step 4: Return File
        - Content-Type: text/html or application/pdf
        - Content-Disposition: attachment; filename="..."
        - Return certificate data
    ↓
Frontend: Download file to user's device
```

**Database Connections:**
- **PostgreSQL** (query by login_id) → Get `certificate_image_id`
- **MongoDB** (query by file_id) → Get certificate file bytes

---

## Database Connection Strategy

### Unique IDs That Connect Both Databases

#### 1. `user_id` (PostgreSQL Primary Key)
- **PostgreSQL**: `user_registrations.id` (Integer, auto-increment)
- **MongoDB**: `metadata.user_id` (Integer)
- **Purpose**: Link all user-related files to user account

#### 2. `application_id` (Unique String)
- **PostgreSQL**: `certificate_applications.application_id` (String, unique, indexed)
- **MongoDB**: `metadata.application_id` (String)
- **Purpose**: Link files to specific application

#### 3. `login_id` (User Identifier)
- **PostgreSQL**: `user_registrations.login_id`, `certificate_applications.login_id`
- **MongoDB**: `metadata.login_id` (String)
- **Purpose**: Easy user-based querying without joins

#### 4. MongoDB `file_id` (ObjectId as String)
- **PostgreSQL**: 
  - `certificate_applications.aadhar_mongo_id` (String)
  - `certificate_applications.certificate_image_id` (String)
- **MongoDB**: GridFS `_id` (ObjectId)
- **Purpose**: Direct reference from PostgreSQL to MongoDB file

---

## Complete Data Flow Example

### Scenario: User Applies for Community Certificate

#### Step 1: User Submits Application

**Frontend Request:**
```javascript
POST /api/certificate/apply
FormData:
  - applicant_name: "John Doe"
  - date_of_birth: "1990-01-15"
  - gender: "Male"
  - address: "123 Main St, Chennai"
  - father_name: "Father Name"
  - mother_name: "Mother Name"
  - certificate_type: "community"
  - login_id: "user123"
  - aadhar_file: [PDF file]
```

**Backend Processing:**

1. **Find User in PostgreSQL:**
   ```python
   user = db.query(UserRegistration).filter(
       UserRegistration.login_id == "user123"
   ).first()
   # Result: user.id = 5
   ```

2. **Check Duplicates:**
   ```python
   existing = db.query(CertificateApplication).filter(
       CertificateApplication.login_id == "user123",
       CertificateApplication.certificate_type == "community",
       CertificateApplication.status.in_(["pending", "processing", "approved"])
   ).first()
   # Result: None (no existing application)
   ```

3. **Generate Application ID:**
   ```python
   application_id = "APP-001234"  # Unique generated ID
   ```

4. **Save Aadhaar to Local Filesystem:**
   ```
   Path: uploads/aadhar/APP-001234.pdf
   Size: 245 KB
   ```

5. **Save Aadhaar to MongoDB:**
   ```python
   aadhar_mongo_id = save_image_to_mongodb(
       image_data=aadhar_bytes,
       filename="aadhar.pdf",
       user_id=5,  # PostgreSQL user_id
       image_type="aadhar",
       metadata={
           "application_id": "APP-001234",
           "certificate_type": "community",
           "login_id": "user123"
       }
   )
   # Result: aadhar_mongo_id = "507f1f77bcf86cd799439011"
   ```

6. **Insert into PostgreSQL:**
   ```python
   new_application = CertificateApplication(
       application_id="APP-001234",
       user_id=5,  # FK to user_registrations
       login_id="user123",
       certificate_type="community",
       applicant_name="John Doe",
       date_of_birth="1990-01-15",
       gender="Male",
       address="123 Main St, Chennai",
       father_name="Father Name",
       mother_name="Mother Name",
       aadhar_file_path="uploads/aadhar/APP-001234.pdf",
       aadhar_mongo_id="507f1f77bcf86cd799439011",  # ← MongoDB connection
       status="pending",
       verification_status="pending",
       estimated_completion_days=3,
       completion_date=datetime.now() + timedelta(minutes=3)
   )
   db.add(new_application)
   db.commit()
   ```

**Database State After Step 1:**

**PostgreSQL:**
```sql
certificate_applications:
  id: 10
  application_id: "APP-001234"
  user_id: 5
  login_id: "user123"
  aadhar_file_path: "uploads/aadhar/APP-001234.pdf"
  aadhar_mongo_id: "507f1f77bcf86cd799439011"  ← MongoDB link
  status: "pending"
```

**MongoDB GridFS:**
```javascript
{
    _id: ObjectId("507f1f77bcf86cd799439011"),
    filename: "aadhar.pdf",
    metadata: {
        user_id: 5,                    ← PostgreSQL link
        application_id: "APP-001234",  ← PostgreSQL link
        login_id: "user123",
        image_type: "aadhar"
    }
}
```

---

#### Step 2: After 3 Minutes - Auto-Generate Certificate

**Backend Check:**
```python
# Called on: GET /api/certificate/status
check_and_generate_certificate(application, db)
```

1. **Check Time:**
   ```python
   created_at = application.created_at  # 2024-01-01 10:00:00
   now = datetime.now()                  # 2024-01-01 10:03:15
   minutes_passed = 3.25  # >= 3 minutes
   ```

2. **Generate Certificate:**
   ```python
   certificate_data = generate_certificate_image(application)
   # Returns: HTML bytes with certificate content
   ```

3. **Save Certificate to MongoDB:**
   ```python
   certificate_image_id = save_image_to_mongodb(
       image_data=certificate_html_bytes,
       filename="APP-001234_certificate.html",
       user_id=5,
       image_type="certificate",
       metadata={
           "application_id": "APP-001234",
           "certificate_type": "community",
           "generated_date": "2024-01-01T10:03:15Z"
       }
   )
   # Result: certificate_image_id = "507f1f77bcf86cd799439012"
   ```

4. **Update PostgreSQL:**
   ```python
   application.status = "approved"
   application.verification_status = "verified"
   application.certificate_image_id = "507f1f77bcf86cd799439012"  # ← MongoDB link
   application.completion_date = datetime.now()
   db.commit()
   ```

**Database State After Step 2:**

**PostgreSQL:**
```sql
certificate_applications:
  id: 10
  application_id: "APP-001234"
  status: "approved"
  certificate_image_id: "507f1f77bcf86cd799439012"  ← MongoDB link
  completion_date: "2024-01-01 10:03:15"
```

**MongoDB GridFS (New File):**
```javascript
{
    _id: ObjectId("507f1f77bcf86cd799439012"),
    filename: "APP-001234_certificate.html",
    metadata: {
        user_id: 5,                    ← PostgreSQL link
        application_id: "APP-001234",  ← PostgreSQL link
        image_type: "certificate",
        generated_date: "2024-01-01T10:03:15Z"
    }
}
```

---

#### Step 3: User Downloads Certificate

**Frontend Request:**
```javascript
GET /api/certificate/download/APP-001234?login_id=user123
```

**Backend Processing:**

1. **Query PostgreSQL:**
   ```python
   application = db.query(CertificateApplication).filter(
       CertificateApplication.application_id == "APP-001234",
       CertificateApplication.login_id == "user123"
   ).first()
   # Result: application found
   # application.certificate_image_id = "507f1f77bcf86cd799439012"
   ```

2. **Retrieve from MongoDB:**
   ```python
   certificate_data = get_image_from_mongodb(
       application.certificate_image_id  # "507f1f77bcf86cd799439012"
   )
   # Result: HTML certificate bytes
   ```

3. **Return File:**
   ```python
   return Response(
       content=certificate_data,
       media_type="text/html; charset=utf-8",
       headers={
           "Content-Disposition": 'attachment; filename="APP-001234_certificate.html"'
       }
   )
   ```

---

## Backend API Endpoints

### User Registration
- **POST** `/api/register`
  - Stores: PostgreSQL only (`user_registrations` table)
  - Returns: Registration ID

### Certificate Application
- **POST** `/api/certificate/apply`
  - Stores: PostgreSQL (`certificate_applications`) + MongoDB GridFS (Aadhaar file)
  - Connections: `aadhar_mongo_id` links PostgreSQL to MongoDB
  - Returns: Application ID, Status

### Certificate Status (Dashboard)
- **POST** `/api/certificate/status`
  - Queries: PostgreSQL by `login_id`
  - Auto-generates certificate if 3 minutes passed
  - Returns: List of applications with status

### Certificate Download
- **GET** `/api/certificate/download/{application_id}`
  - Queries: PostgreSQL for application metadata
  - Retrieves: Certificate file from MongoDB using `certificate_image_id`
  - Returns: Certificate file (HTML/PDF)

---

## Code Structure Summary

### Key Files

#### `model.py` - Database Models
- Defines PostgreSQL tables using SQLAlchemy ORM
- `UserRegistration`: User account model
- `CertificateApplication`: Application model with MongoDB links
- Relationships: One-to-many (User → Applications)

#### `mongodb.py` - MongoDB Operations
- Connection management with error handling
- GridFS file operations:
  - `save_image_to_mongodb()`: Save files with metadata
  - `get_image_from_mongodb()`: Retrieve files by ID
  - `get_user_images()`: Query files by user_id
  - `delete_image_from_mongodb()`: Delete files

#### `app.py` - FastAPI Backend
- **Routes:**
  - `/api/register`: User registration
  - `/api/certificate/apply`: Submit application
  - `/api/certificate/status`: Get applications
  - `/api/certificate/download/{id}`: Download certificate
- **Functions:**
  - `generate_application_id()`: Create unique application IDs
  - `check_and_generate_certificate()`: Auto-generate after 3 minutes
  - `generate_certificate_image()`: Create certificate HTML/PDF

#### `static/js/app.js` - Frontend
- Form submission handlers
- API calls to backend
- Dashboard auto-refresh (every 5 seconds)
- Download button handlers

---

## Database Query Examples

### Query All Applications for a User
```python
# PostgreSQL Query
applications = db.query(CertificateApplication).filter(
    CertificateApplication.login_id == "user123"
).order_by(CertificateApplication.created_at.desc()).all()

# Result: List of applications with all metadata
```

### Retrieve Aadhaar File from MongoDB
```python
# Get MongoDB file_id from PostgreSQL
application = db.query(CertificateApplication).filter(
    CertificateApplication.application_id == "APP-001234"
).first()
aadhar_file_id = application.aadhar_mongo_id  # "507f1f77bcf86cd799439011"

# Retrieve from MongoDB
aadhar_bytes = get_image_from_mongodb(aadhar_file_id)
```

### Query All User Files from MongoDB
```python
# MongoDB Query using user_id
user_images = get_user_images(
    user_id=5,  # From PostgreSQL user_registrations.id
    image_type="aadhar"  # Optional filter
)

# Result: List of all Aadhaar files for user_id=5
```

---

## Key Design Patterns

### 1. **Hybrid Storage Architecture**
- **Structured Data** → PostgreSQL (fast queries, relationships)
- **Binary Files** → MongoDB GridFS (scalable, metadata searchable)

### 2. **Unique ID Linking**
- PostgreSQL stores MongoDB file_ids as strings
- MongoDB stores PostgreSQL IDs in metadata
- Bidirectional linking for easy querying

### 3. **User-Based Access Control**
- All queries filtered by `login_id`
- Ensures users only access their own data
- No need for complex joins

### 4. **Graceful Degradation**
- MongoDB optional (app works without it)
- Falls back to local filesystem storage
- No single point of failure

---

## Summary

### Database Connections
1. **PostgreSQL** ↔ **MongoDB**: Linked via unique IDs
   - `user_id` (PostgreSQL) ↔ `metadata.user_id` (MongoDB)
   - `application_id` (PostgreSQL) ↔ `metadata.application_id` (MongoDB)
   - `file_id` (MongoDB) ↔ `aadhar_mongo_id` / `certificate_image_id` (PostgreSQL)

### Data Flow
1. **Application Submission** → PostgreSQL + MongoDB (Aadhaar)
2. **Certificate Generation** → MongoDB (Certificate file) + PostgreSQL update
3. **Download** → PostgreSQL query → MongoDB retrieval → File download

### Storage Strategy
- **Metadata** → PostgreSQL (fast queries, relationships)
- **Files** → MongoDB GridFS (scalable, efficient)
- **Backup** → Local filesystem (redundancy)

This architecture provides:
- ✅ Fast queries (PostgreSQL)
- ✅ Scalable file storage (MongoDB)
- ✅ Strong data integrity (foreign keys)
- ✅ Easy user-based access (login_id filtering)
- ✅ Flexible metadata search (MongoDB)

---

**Document Version:** 1.0  
**Last Updated:** 2024  
**Author:** e-Sevai Development Team

