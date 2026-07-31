# Email Setup Guide - Password Reset Feature

## Quick Setup (5 minutes)

The forgot password feature requires SMTP configuration to send emails. Follow these steps:

---

## Option 1: Gmail (Recommended - FREE)

### Step 1: Enable 2-Factor Authentication
1. Go to https://myaccount.google.com/security
2. Sign in with your Gmail account
3. Find "2-Step Verification" and click it
4. Follow Google's steps to enable it (you'll get verification codes via phone/app)

### Step 2: Generate App Password
1. Go to https://myaccount.google.com/apppasswords
2. Sign in again if needed
3. Select:
   - **App**: Mail
   - **Device**: Windows Computer (or your OS)
4. Click "Generate"
5. Google will show a **16-character password** - copy it exactly as shown

### Step 3: Update `.env` File
Open `.env` in the project root and update:

```
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=xxxx xxxx xxxx xxxx
```

**Example:**
```
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=john.doe@gmail.com
SMTP_PASSWORD=abcd efgh ijkl mnop
```

### Step 4: Test
1. Restart Flask app: `python app.py`
2. Go to login page → "Forgot Password"
3. Enter your Gmail address
4. You should receive the email in **1-2 seconds**

⚠️ **Common Issue**: Check your **Spam/Promotions** folder if you don't see the email

---

## Option 2: Mailtrap (For Testing Only)

Mailtrap captures emails without actually sending them (good for development testing).

### Step 1: Create Mailtrap Account
1. Go to https://mailtrap.io
2. Click "Sign Up" → create free account
3. Verify your email

### Step 2: Get SMTP Credentials
1. Click **Email Sending** → **Inboxes**
2. Select your inbox
3. Click **SMTP Settings**
4. Copy:
   - **Username**
   - **Password**

### Step 3: Update `.env` File
```
SMTP_SERVER=smtp.mailtrap.io
SMTP_PORT=587
SMTP_USER=your_mailtrap_username
SMTP_PASSWORD=your_mailtrap_password
```

### Step 4: Test
1. Restart Flask: `python app.py`
2. Go to forgot password
3. Enter any email
4. Check Mailtrap inbox to see the test email

---

## Troubleshooting

### "Email system not configured" message appears
**Solution**:
- Open `.env` file
- Check that `SMTP_USER` and `SMTP_PASSWORD` don't contain `your_`
- Verify no spaces at beginning/end of values
- Save and restart Flask

### Gmail says "Less secure app access"
**Solution**:
- You MUST use **App Password** (the 16-character code from Step 2)
- Regular Gmail password won't work
- Never use your Gmail password directly

### "Authentication failed" error
**Solution**:
- Double-check the 16-character app password (includes spaces)
- Make sure 2FA is enabled on Gmail
- Try copying the password again from Google
- Restart Flask after updating `.env`

### Email goes to Spam
**Solution**:
- Normal for Gmail App Passwords
- Tell users to check spam folder
- Whitelist your app's sender address in Gmail

---

## Quick Checklist

- [ ] 2FA enabled on Gmail account
- [ ] App Password generated (16 characters)
- [ ] `.env` file updated with credentials
- [ ] No "your_" placeholder text in `.env`
- [ ] Flask restarted after `.env` changes
- [ ] Test email received

---

## Security Notes

✅ **Safe to:**
- Use a Gmail account dedicated to the app
- Share `.env` only with authorized developers
- Use Gmail app passwords (they're secure and revocable)

❌ **Never:**
- Use your main Gmail password
- Commit `.env` to GitHub
- Share SMTP credentials publicly
- Use old/unused accounts

---

## Need Help?

If emails still aren't working:
1. Check the Flask console for error messages
2. Verify `.env` has no typos
3. Test with Mailtrap first (easier to debug)
4. Restart the entire Flask application

Good luck! 🚀
