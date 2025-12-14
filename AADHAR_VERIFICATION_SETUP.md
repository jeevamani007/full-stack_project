1. User Applies Form
   ↓
2. Check Duplicates (strict - same certificate type)
   ├─ Duplicate Found → Reject
   └─ No Duplicate → Continue
   ↓
3. Verify Name & Aadhaar (against user_registrations)
   ↓
4. Upload Aadhaar File
   ↓
5. Save Aadhaar to MongoDB (PRIMARY)
   ├─ Success → Continue
   └─ Failure → Log error, continue with local storage
   ↓
6. Save Application to PostgreSQL
   ↓
7. Wait 3 Minutes
   ↓
8. Generate Certificate Image
   ↓
9. Save Certificate to MongoDB (PRIMARY)
   ├─ Success → Update PostgreSQL, status = "approved"
   └─ Failure → Keep status = "processing", retry later
   ↓
10. User Downloads Certificate
    ↓
11. Search by application_id → Get from MongoDB → Return Image