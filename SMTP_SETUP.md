# SMTP Setup Guide for Password Reset Emails

## Overview
The forgot-password feature requires SMTP credentials to send reset emails. You have two options:

---

## Option 1: Using Mailtrap (Recommended for Testing)

Mailtrap is a free email testing service that captures all test emails without actually sending them.

### Steps:
1. Go to https://mailtrap.io
2. Click **Sign Up** and create a free account
3. Create a new **Inbox** (e.g., "Energy System Test")
4. Go to **Email Sending** → **SMTP Settings**
5. Copy the **Username** and **Password**
6. Update your `.env` file:
   ```
   SMTP_SERVER=smtp.mailtrap.io
   SMTP_PORT=587
   SMTP_USER=<your_mailtrap_username>
   SMTP_PASSWORD=<your_mailtrap_password>
   ```
7. Restart the Flask app
8. Test: Go to `/forgot-password`, enter any email, and click "Send Reset Link"
9. Check the Mailtrap inbox to see the test email

---

## Option 2: Using Gmail

### Steps:
1. **Enable 2-Factor Authentication** on your Google account:
   - Go to https://myaccount.google.com/security
   - Enable "2-Step Verification"

2. **Generate an App Password**:
   - Go to https://myaccount.google.com/apppasswords
   - Select "Mail" and "Windows Computer"
   - Google will generate a 16-character password
   - Copy this password (you'll use it as SMTP_PASSWORD)

3. **Update your `.env` file**:
   ```
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASSWORD=<your_16_char_app_password>
   ```
   **Note**: Use the 16-character App Password, NOT your regular Gmail password

4. **Restart the Flask app**

5. **Test**: Go to `/forgot-password` and enter your actual Gmail address

---

## Troubleshooting

### Email still not sending?

1. **Check if credentials are set**:
   - Open your `.env` file
   - Verify `SMTP_USER` and `SMTP_PASSWORD` are not empty

2. **Test the SMTP connection**:
   ```bash
   python -c "from utils.notification_service import NotificationService; from config import Config; ns = NotificationService({'server': Config.SMTP_SERVER, 'port': Config.SMTP_PORT, 'user': Config.SMTP_USER, 'password': Config.SMTP_PASSWORD}); print(ns.send_email('test@example.com', 'Test', 'Hello'))"
   ```

3. **Check the error message**:
   - After submitting the forgot-password form, an error message will show if SMTP fails
   - It will display the actual reason (e.g., authentication failed, connection timeout)

4. **For Gmail specifically**:
   - Make sure you used an **App Password**, not your regular Gmail password
   - If 2FA is disabled, Gmail may block "Less secure apps"

---

## Email Content

When a user requests a password reset, they receive an email with:
- A message confirming the reset request
- A link back to the login page
- A note that they can ignore the email if they didn't request the reset

After they log in, they can change their password via the profile page.
