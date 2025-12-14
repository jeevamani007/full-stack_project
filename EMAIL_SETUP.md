# Email OTP Setup Guide

## Configuration for Gmail (jeevabsccs@gmail.com)

To enable email OTP functionality, you need to set up environment variables:

### Option 1: Set Environment Variables (Windows PowerShell)
```powershell
$env:SMTP_USERNAME="jeevabsccs@gmail.com"
$env:SMTP_PASSWORD="your_app_password_here"
$env:SMTP_SERVER="smtp.gmail.com"
$env:SMTP_PORT="587"
```

### Option 2: Create .env file (if using python-dotenv)
Create a `.env` file in the project root:
```
SMTP_USERNAME=jeevabsccs@gmail.com
SMTP_PASSWORD=your_app_password_here
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
OTP_EXPIRY_MINUTES=5
```

## Important: Gmail App Password Required

**You CANNOT use your regular Gmail password!**

For Gmail, you must generate an **App Password**:

1. Go to: https://myaccount.google.com/apppasswords
2. Sign in with jeevabsccs@gmail.com
3. Select "Mail" and "Other (Custom name)"
4. Enter "e-Sevai OTP" as the name
5. Click "Generate"
6. Copy the 16-character password (no spaces)
7. Use this password in `SMTP_PASSWORD` environment variable

## Testing Email Configuration

After setting up, restart your FastAPI server and try the login flow:
1. Register a user with an email
2. Login with login_id, email, and password
3. Check the email inbox for the OTP code

## Troubleshooting

- **Authentication Error**: Make sure you're using an App Password, not your regular password
- **Connection Timeout**: Check your firewall/antivirus settings
- **Port 587 blocked**: Try port 465 with SSL instead (requires code modification)

