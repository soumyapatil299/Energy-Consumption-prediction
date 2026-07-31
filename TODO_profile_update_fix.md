# TODO - Update Profile Button Fix

- [x] Add a safe API endpoint `PUT /api/user/profile/update` in `app.py` that updates `users.username` and `users.email` with validation + error handling.
- [x] Update `templates/profile_enhanced.html` so clicking **Update Profile** uses `fetch` to call `PUT /api/user/profile/update`.
- [x] Ensure **no page refresh** happens during update.
- [x] Ensure success/error messages display via a template-local toast function.
- [x] Ensure UI fields update immediately after successful backend response.

- [ ] Quick manual test steps: load /profile, edit username/email, click Update Profile, verify toast + fields + backend DB.
