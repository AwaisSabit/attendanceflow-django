"""Production security review for AttendFlow.

Reads the settings as configured and reports problems. This is a review,
not a fix: it prints PASS/FAIL per check and exits non-zero on any FAIL.
Run: python scripts/security_review.py

Checks: secret key is not the dev default, DEBUG is off for production,
ALLOWED_HOSTS is set, the company networks are not the example default,
media/selfies are gitignored, and no .env file is tracked by git.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "attendflow.settings")

import django  # noqa: E402
from django.conf import settings  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def main():
    django.setup()
    check(
        "SECRET_KEY is not the dev default",
        settings.SECRET_KEY != "django-insecure-dev-only-change-me",
        "set ATTENDFLOW_SECRET_KEY in production" if settings.SECRET_KEY == "django-insecure-dev-only-change-me" else "",
    )
    check("DEBUG is off", not settings.DEBUG, "DEBUG=1 in this run; set ATTENDFLOW_DEBUG=0 in production")
    check("ALLOWED_HOSTS is not empty", bool(settings.ALLOWED_HOSTS))
    check(
        "Company networks are not only the example default",
        settings.COMPANY_NETWORKS != ["192.168.1.0/24"],
        "set ATTENDFLOW_NETWORKS to the real office range",
    )
    gitignore = (ROOT / ".gitignore").read_text()
    for entry in (".env", "media/", "db.sqlite3", ".venv/"):
        check(f".gitignore covers {entry}", entry in gitignore)
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True
    ).stdout.splitlines()
    check("No .env file is tracked", not any(f == ".env" or f.endswith("/.env") for f in tracked))
    check("No selfie under media/ is tracked", not any(f.startswith("media/") for f in tracked))
    check("No db.sqlite3 is tracked", "db.sqlite3" not in tracked)
    check("TIME_ZONE is Asia/Karachi", settings.TIME_ZONE == "Asia/Karachi")
    check("CSRF middleware is enabled", "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE)
    check(
        "Password validators are configured",
        len(settings.AUTH_PASSWORD_VALIDATORS) >= 4,
    )

    print()
    if failures:
        print(f"Security review: {len(failures)} FAILING check(s). Do not deploy until fixed.")
        return 1
    print("Security review: all checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
