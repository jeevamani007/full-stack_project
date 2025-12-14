# Fix: Data Still Going to Legacy Table

## Problem
Users report that data is still being inserted into the legacy `certificate_applications` table instead of the new separate tables.

## Root Cause Analysis

The code has been updated to use the new tables:
- ✅ `CommunityCertificateApplication` for community certificates
- ✅ `OBCCertificateApplication` for OBC certificates  
- ✅ `IncomeCertificateApplication` for income certificates

However, if data is still going to the legacy table, possible causes:

1. **Old code still running** - Server needs to be restarted
2. **Database transaction issue** - Commit might be failing silently
3. **Table doesn't exist** - New tables might not be created in database
4. **Code path issue** - There might be another endpoint inserting data

## Solution Applied

### 1. Added Debug Logging
Added logging to verify which table is being used:
```python
table_name = new_application.__tablename__
print(f"✓ Application created in table '{table_name}': {application_id}")
print(f"  → Model class: {type(new_application).__name__}")
```

### 2. Verified Table Creation
✅ Tables created successfully using `python create_tables.py`

### 3. Code Verification
✅ All endpoints updated to use new tables:
- `apply_certificate` → Uses `CommunityCertificateApplication` or `OBCCertificateApplication`
- `apply_income_certificate` → Uses `IncomeCertificateApplication`

## Action Items

1. **Restart the server** to ensure new code is running:
   ```bash
   # Stop current server (Ctrl+C)
   # Start server again
   python app.py
   # or
   uvicorn app:app --reload
   ```

2. **Check server logs** when user applies:
   - Look for: `✓ Application created in table 'community_certificate_applications'`
   - Should see table name, not `certificate_applications`

3. **Verify database directly**:
   ```sql
   -- Check new tables
   SELECT COUNT(*) FROM community_certificate_applications;
   SELECT COUNT(*) FROM obc_certificate_applications;
   SELECT COUNT(*) FROM income_certificate_applications;
   
   -- Check legacy table (should be empty for new applications)
   SELECT COUNT(*) FROM certificate_applications 
   WHERE created_at > NOW() - INTERVAL '1 day';
   ```

4. **If legacy table still has data**, check:
   - Server restart needed?
   - Database connection pointing to correct database?
   - Any other code paths inserting data?

## Expected Behavior

After fix:
- ✅ Community applications → `community_certificate_applications` table
- ✅ OBC applications → `obc_certificate_applications` table
- ✅ Income applications → `income_certificate_applications` table
- ❌ Legacy `certificate_applications` table should NOT receive new data

## Debug Output

When application is submitted, you should see in server logs:
```
✓ Application created in table 'community_certificate_applications': APP-COMM-XXXXXX
  → Certificate type: community
  → Model class: CommunityCertificateApplication
```

If you see `certificate_applications` in the log, the old code is still running.

