# AttendFlow

A company attendance system that only lets an employee mark attendance when
they are actually at the office — on the company WiFi, inside the office
geofence, with a live selfie.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## How it works

- **Company WiFi gate (the core rule).** The server checks the request's IP
  against the company network ranges with Python's `ipaddress` module
  (`is_company_wifi`). Set the real office range with the `ATTENDFLOW_NETWORKS`
  env var (comma-separated CIDRs). The default `192.168.1.0/24` is a
  documented example only — the admin must change it.
- **Office geofence.** The mark page asks the browser for GPS location
  (`navigator.geolocation`) and the server validates it with the Haversine
  formula. Office latitude/longitude/radius come from `ATTENDFLOW_OFFICE_LAT`,
  `ATTENDFLOW_OFFICE_LON` and `ATTENDFLOW_GEOFENCE_METERS` (defaults: Lahore
  31.5204, 74.3587, 200 metres). Outside the radius is denied and logged.
- **Live selfie.** The page opens the phone/laptop camera with `getUserMedia`
  — file uploads are not accepted. The photo is posted as a data URL, decoded
  on the server, and checked with OpenCV Haar cascade face detection
  (`opencv-python-headless`). No visible face means the attempt is rejected.
  Selfies are stored under `media/selfies/<date>/<employee>/` (gitignored).
- **Check-in / check-out rules.** One check-in and one check-out per employee
  per day (duplicate attempts rejected, enforced by a database unique
  constraint as well). Check-out needs a check-in first. Office hours default
  to 09:00–18:00 (`ATTENDFLOW_OFFICE_START` / `ATTENDFLOW_OFFICE_END`) with a
  15-minute late grace period. Late, early-leave and overtime flags are
  recorded, and working hours (check-out minus check-in) are shown on the
  record and in reports.
- **Dashboards.** Employees see today's status, this month's present / late /
  absent days, total hours and their own history. Admins see who's in, who's
  late and who's absent today, a monthly summary, and a per-employee detail
  page showing the registered profile photo next to today's selfie.
- **Reports.** Monthly report with working hours and overtime, plus CSV
  export.
- **Leave and holidays.** Employees request leave (dates + reason); an admin
  approves or rejects. Approved leave counts as leave, not absent. Admin
  holidays are excluded from absent counts and shown on the office calendar.
- **Audit log.** Every mark attempt is logged — successes and denials — with
  employee, time, client IP, location and the reason when denied.

## Run it locally

```bash
cd attendflow-django
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # then edit it: set a secret key and the real office network
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
ATTENDFLOW_NETWORKS=127.0.0.1/32,192.168.1.0/24 .venv/bin/python manage.py runserver
```

Demo logins (dev only):

- Employee: `demo-employee` / `DemoPass123!`
- Admin: `demo-admin` / `DemoPass123!`

The `127.0.0.1/32` entry in `ATTENDFLOW_NETWORKS` is what lets the demo work
on your own machine — remove it on a real office server and use the real
office range. A superuser can also be made with `createsuperuser`.

## Configuration

| Setting | Env var | Default |
|---|---|---|
| Secret key | `ATTENDFLOW_SECRET_KEY` | dev-only placeholder |
| Debug | `ATTENDFLOW_DEBUG` | `1` |
| Allowed hosts | `ATTENDFLOW_ALLOWED_HOSTS` | `127.0.0.1,localhost` |
| Company networks | `ATTENDFLOW_NETWORKS` | `192.168.1.0/24` (example only) |
| Office latitude | `ATTENDFLOW_OFFICE_LAT` | `31.5204` |
| Office longitude | `ATTENDFLOW_OFFICE_LON` | `74.3587` |
| Geofence radius | `ATTENDFLOW_GEOFENCE_METERS` | `200` |
| Office start | `ATTENDFLOW_OFFICE_START` | `09:00` |
| Office end | `ATTENDFLOW_OFFICE_END` | `18:00` |
| Late grace | `ATTENDFLOW_LATE_GRACE_MINUTES` | `15` |
| Database | `DATABASE_URL` | SQLite (`db.sqlite3`) |

Postgres is used when `DATABASE_URL` is set, e.g.
`postgres://user:pass@localhost:5432/attendflow`.

## Tests and checks

```bash
.venv/bin/python manage.py test          # full test suite
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python scripts/smoke_test.py   # page smoke test
.venv/bin/python scripts/security_review.py  # production security review
```

## Honest limits

- **The IP check cannot see the WiFi network name (SSID).** A browser cannot
  tell the server which WiFi network it is on. The server only sees the
  network address, so the admin must set the real office range. If an
  employee's home network happens to use the same range, the gate cannot tell
  the difference.
- **GPS can be spoofed** on a rooted or developer-mode phone, so the geofence
  is a soft check, not proof of presence.
- **The face check confirms a face is visible; it is NOT liveness detection
  and it does not verify identity.** A printed photo of a face could still
  pass. The admin is expected to eyeball the selfie against the registered
  profile photo on the employee detail page.
- **This is a demo, not production.** No HTTPS by default, no rate limiting,
  no real biometric identity, and selfies are stored as plain files. Run
  `scripts/security_review.py` before any real deployment and fix what it
  flags (secret key, `DEBUG=0`, real office networks).
- OpenCV is pinned to `opencv-python-headless==4.10.0.84`: the 5.x releases
  dropped the legacy Haar cascade API this project uses.

## Version

1.0.0 — see `RELEASE_NOTES.md`.
