# Database Table Fields vs HTML Form Inputs Mapping

## ✅ Field Mapping Verification

### 1. Community Certificate Table (`community_certificate_applications`)

| Database Field | HTML Form Field | Status | Notes |
|---------------|-----------------|--------|-------|
| `applicant_name` | `name="applicant_name"` | ✅ | Required |
| `date_of_birth` | `name="date_of_birth"` | ✅ | Required, type="date" |
| `gender` | `name="gender"` | ✅ | Required, select dropdown |
| `address` | `name="address"` | ✅ | Required, textarea |
| `father_name` | `name="father_name"` | ✅ | Optional |
| `mother_name` | `name="mother_name"` | ✅ | Optional |
| `aadhar_file` | `name="aadhar_file"` | ✅ | Required, file upload |
| `login_id` | `name="login_id"` (hidden) | ✅ | From session storage |
| `certificate_type` | `name="certificate_type"` (hidden) | ✅ | Set to "community" or "obc" |

**Backend Endpoint:** `/api/certificate/apply`
**Form Fields:** `applicant_name`, `date_of_birth`, `gender`, `address`, `father_name`, `mother_name`, `certificate_type`, `login_id`, `aadhar_file`

---

### 2. OBC Certificate Table (`obc_certificate_applications`)

| Database Field | HTML Form Field | Status | Notes |
|---------------|-----------------|--------|-------|
| `applicant_name` | `name="applicant_name"` | ✅ | Required |
| `date_of_birth` | `name="date_of_birth"` | ✅ | Required, type="date" |
| `gender` | `name="gender"` | ✅ | Required, select dropdown |
| `address` | `name="address"` | ✅ | Required, textarea |
| `father_name` | `name="father_name"` | ✅ | Optional |
| `mother_name` | `name="mother_name"` | ✅ | Optional |
| `aadhar_file` | `name="aadhar_file"` | ✅ | Required, file upload |
| `login_id` | `name="login_id"` (hidden) | ✅ | From session storage |
| `certificate_type` | `name="certificate_type"` (hidden) | ✅ | Set to "obc" |

**Backend Endpoint:** `/api/certificate/apply`
**Form Fields:** `applicant_name`, `date_of_birth`, `gender`, `address`, `father_name`, `mother_name`, `certificate_type`, `login_id`, `aadhar_file`

---

### 3. Income Certificate Table (`income_certificate_applications`)

| Database Field | HTML Form Field | Status | Notes |
|---------------|-----------------|--------|-------|
| `applicant_name` | `name="applicant_name"` | ✅ | Required |
| `date_of_birth` | `name="date_of_birth"` | ✅ | **FIXED** - Optional, type="text" (DD-MM-YYYY) |
| `father_name` | `name="father_name"` | ✅ | Required |
| `income_amount` | `name="income_amount"` | ✅ | Required, type="number" |
| `aadhar_file` | `name="aadhar_file"` | ✅ | Required, file upload (JPG/PNG) |
| `salary_slip_file` | `name="salary_slip_file"` | ✅ | Required, file upload (PDF/JPG/PNG) |
| `login_id` | `name="login_id"` (hidden) | ✅ | From session storage |
| `certificate_type` | `name="certificate_type"` (hidden) | ✅ | Set to "income" |

**Backend Endpoint:** `/api/certificate/apply/income`
**Form Fields:** `applicant_name`, `father_name`, `income_amount`, `date_of_birth` (optional), `login_id`, `aadhar_file`, `salary_slip_file`

---

## 🔗 Foreign Key Relationships

All certificate tables connect to `user_registrations` via:
- **Foreign Key:** `user_id` → `user_registrations.id`

## 🔗 MongoDB Connections

All certificate tables connect to MongoDB GridFS via:
- **Aadhaar:** `aadhar_mongo_id` → MongoDB GridFS file_id
- **Certificate:** `certificate_image_id` → MongoDB GridFS file_id
- **Salary Slip (Income only):** `salary_slip_mongo_id` → MongoDB GridFS file_id

---

## ✅ Verification Status

- ✅ All database fields have corresponding HTML form inputs
- ✅ All required fields are marked with `required` attribute
- ✅ All optional fields are properly handled
- ✅ Date of birth field added to Income Certificate form
- ✅ Backend endpoints accept all form fields
- ✅ Foreign key relationships properly defined
- ✅ MongoDB connections properly configured

---

## 📝 Notes

1. **Date of Birth Format:**
   - Community/OBC: HTML5 `type="date"` (YYYY-MM-DD)
   - Income: Text input with format hint (DD-MM-YYYY)

2. **File Uploads:**
   - Community/OBC: Aadhaar only (PDF/JPG/PNG)
   - Income: Aadhaar (JPG/PNG) + Salary Slip (PDF/JPG/PNG)

3. **Hidden Fields:**
   - `login_id`: Retrieved from session/local storage
   - `certificate_type`: Set based on certificate type








