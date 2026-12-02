# AttendFlow — Release Notes

## Version 1.0.0

First release: a complete company attendance system.

### What it does

- Company WiFi gate: attendance only from the office network ranges
  (`ATTENDFLOW_NETWORKS`, checked with Python's `ipaddress` module).
- Office geofence: browser GPS validated on the server with the Haversine
  formula (Lahore defaults, 200 m radius).
- Live camera selfie on check-in and check-out, with OpenCV Haar cascade
  face detection. No face visible means the attempt is rejected.
- One check-in and one check-out per employee per day, with a database-level
  duplicate guard. Check-out needs a check-in first.
- Late flag (after office start + 15-minute grace), early-leave flag, overtime
  and working hours on every record.
- Employee dashboard: today, this month (present / late / absent / hours),
  and personal history.
- Admin dashboard: who's in, who's late, who's absent, monthly summary, and
  per-employee detail with the profile photo next to today's selfie.
- Monthly report with working hours and overtime, plus CSV export.
- Leave requests with admin approve/reject; approved leave is not absent.
- Holidays with an office calendar; holidays are not absent days.
- Audit log of every mark attempt — successes and denials — with employee,
  time, client IP, location and denial reason.
- Demo data seed command (`seed_demo`): demo-employee / DemoPass123!.
- Security review and smoke test scripts under `scripts/`.

### Known limits (see README for the full list)

- The IP check cannot see the WiFi network name (SSID).
- GPS can be spoofed on a rooted phone.
- The face check is presence-only, not liveness detection and not identity
  verification — a printed photo could pass.
- Demo, not production: no HTTPS by default, no rate limiting, no real
  biometric identity.
