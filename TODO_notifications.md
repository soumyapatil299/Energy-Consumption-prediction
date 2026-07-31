# Notification channels fix checklist

## Step 1 — Persist notification preferences
- Add DB fields/table for: email_alerts_enabled, push_alerts_enabled, sms_alerts_enabled per user.
- Add API endpoints:
  - `GET /api/notification-settings`
  - `POST /api/notification-settings`

## Step 2 — Wire UI toggles
- Update `templates/alerts.html` + `templates/alert.html`:
  - load checkbox states from backend
  - save checkbox states via POST

## Step 3 — Wire alert sending to enabled channels
- Update `app.py` anomaly alert path to:
  - send email only if email enabled
  - send push only if push enabled
  - send SMS only if sms enabled

## Step 4 — Implement SMS (Twilio)
- Add Twilio-based `send_sms` in `utils/notification_service.py`.
- Add config/env handling and clear errors/logs if Twilio creds missing.

## Step 5 — Implement push (working fallback)
- Keep push minimal working:
  - if real web-push not set up, implement in-app notification or best-effort browser notification.

## Step 6 — Test
- Manual test: toggle settings, refresh, trigger alert.
- Confirm channel behavior matches toggles.

## Implementation note
- Code changes will be applied in the next step: DB + APIs first, then UI wiring, then sending logic + Twilio SMS + push fallback.
