# Database Table Fixes Summary

## Problem
The backend was inserting data into the legacy `CertificateApplication` table instead of the new separate tables:
- `CommunityCertificateApplication`
- `OBCCertificateApplication`
- `IncomeCertificateApplication`

## Fixes Applied

### 1. **apply_certificate Endpoint** (Community & OBC)
- ✅ Updated to use `CommunityCertificateApplication` or `OBCCertificateApplication` based on `certificate_type`
- ✅ Updated duplicate check to query the correct table
- ✅ All HTML form fields properly mapped to database columns

### 2. **apply_income_certificate Endpoint** (Income)
- ✅ Updated to use `IncomeCertificateApplication` instead of `CertificateApplication`
- ✅ Updated duplicate check to query `IncomeCertificateApplication` table
- ✅ All HTML form fields properly mapped to database columns

### 3. **get_certificate_status Endpoint**
- ✅ Updated to query all three tables (`CommunityCertificateApplication`, `OBCCertificateApplication`, `IncomeCertificateApplication`)
- ✅ Combines results from all three tables
- ✅ Sorts by `created_at` descending

### 4. **download_certificate Endpoint**
- ✅ Updated to search all three tables for the application
- ✅ Sets `certificate_type` attribute dynamically

### 5. **Helper Functions**
- ✅ `check_and_generate_certificate()` - Updated to work with all three table types
- ✅ `generate_certificate_image()` - Updated to use `getattr()` for `certificate_type`
- ✅ `generate_certificate_html()` - Updated to use `getattr()` for `certificate_type`

## HTML Input → Database Field Mapping

### Community & OBC Certificate (`certificate_apply.html`)
| HTML Input Name | Database Column | Table |
|----------------|----------------|-------|
| `applicant_name` | `applicant_name` | CommunityCertificateApplication / OBCCertificateApplication |
| `date_of_birth` | `date_of_birth` | CommunityCertificateApplication / OBCCertificateApplication |
| `gender` | `gender` | CommunityCertificateApplication / OBCCertificateApplication |
| `address` | `address` | CommunityCertificateApplication / OBCCertificateApplication |
| `father_name` | `father_name` | CommunityCertificateApplication / OBCCertificateApplication |
| `mother_name` | `mother_name` | CommunityCertificateApplication / OBCCertificateApplication |
| `aadhar_file` | `aadhar_mongo_id` (MongoDB) | CommunityCertificateApplication / OBCCertificateApplication |
| `login_id` (hidden) | `login_id` | CommunityCertificateApplication / OBCCertificateApplication |
| `certificate_type` (hidden) | N/A (determines which table) | N/A |

### Income Certificate (`certificate_apply_income.html`)
| HTML Input Name | Database Column | Table |
|----------------|----------------|-------|
| `applicant_name` | `applicant_name` | IncomeCertificateApplication |
| `father_name` | `father_name` | IncomeCertificateApplication |
| `date_of_birth` | `date_of_birth` | IncomeCertificateApplication |
| `income_amount` | `income_amount` | IncomeCertificateApplication |
| `aadhar_file` | `aadhar_mongo_id` (MongoDB) | IncomeCertificateApplication |
| `salary_slip_file` | `salary_slip_mongo_id` (MongoDB) | IncomeCertificateApplication |
| `login_id` (hidden) | `login_id` | IncomeCertificateApplication |

## Database Connections

### PostgreSQL Tables
- `user_registrations` - User registration data
- `community_certificate_applications` - Community certificate applications
- `obc_certificate_applications` - OBC certificate applications
- `income_certificate_applications` - Income certificate applications

### MongoDB Collections (via GridFS)
- Aadhaar documents stored with `aadhar_mongo_id`
- Salary slip documents stored with `salary_slip_mongo_id`
- Certificate images stored with `certificate_image_id`

### Foreign Key Relationships
- All certificate tables have `user_id` → `user_registrations.id`
- All certificate tables have `login_id` for easy querying
- All certificate tables have MongoDB IDs for file storage

## Verification Checklist

✅ All three tables are being used correctly
✅ Duplicate checks query the correct tables
✅ Status endpoint queries all three tables
✅ Download endpoint searches all three tables
✅ Certificate generation works with all three types
✅ All HTML inputs map to database columns
✅ MongoDB connections via GridFS IDs
✅ Foreign key relationships maintained

## Testing Recommendations

1. **Test Community Certificate Application**
   - Submit form → Check `community_certificate_applications` table
   - Verify all fields are populated correctly

2. **Test OBC Certificate Application**
   - Submit form → Check `obc_certificate_applications` table
   - Verify all fields are populated correctly

3. **Test Income Certificate Application**
   - Submit form → Check `income_certificate_applications` table
   - Verify all fields are populated correctly

4. **Test Status Endpoint**
   - Should return applications from all three tables
   - Should be sorted by `created_at` descending

5. **Test Download Endpoint**
   - Should find applications from any of the three tables
   - Should generate and download certificates correctly







