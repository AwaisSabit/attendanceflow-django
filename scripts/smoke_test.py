"""Smoke test for AttendFlow.

Runs Django's system check, verifies there are no unmade migrations, then
exercises the main pages with the test client (home, login, register,
dashboard redirect, mark page, admin dashboard redirect). Exits non-zero
on any failure.

Run: python scripts/smoke_test.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "attendflow.settings")
os.environ.setdefault("ATTENDFLOW_ALLOWED_HOSTS", "127.0.0.1,localhost,testserver")

import django  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def main():
    django.setup()
    setup_test_environment()
    from django.test.runner import DiscoverRunner

    runner = DiscoverRunner(interactive=False)
    old_config = runner.setup_databases()

    try:
        print("== Django system check ==")
        call_command("check")
        print("== Migrations check ==")
        call_command("makemigrations", "--check", "--dry-run")

        from django.contrib.auth.models import User

        User.objects.create_superuser("smoke-admin", "admin@example.com", "SmokePass123!")
        User.objects.create_user("smoke-emp", password="SmokePass123!")

        client = Client()
        check("Home page loads", client.get("/").status_code == 200)
        check("Login page loads", client.get("/accounts/login/").status_code == 200)
        check("Register page loads", client.get("/accounts/register/").status_code == 200)
        check(
            "Dashboard redirects anonymous users to login",
            client.get("/attendance/dashboard/").status_code == 302,
        )
        check("Employee can log in", client.login(username="smoke-emp", password="SmokePass123!"))
        check("Dashboard loads for employee", client.get("/attendance/dashboard/").status_code == 200)
        check("Mark page loads for employee", client.get("/attendance/mark/").status_code == 200)
        check("Calendar loads for employee", client.get("/attendance/calendar/").status_code == 200)
        check(
            "Admin dashboard redirects non-staff",
            client.get("/attendance/admin-dashboard/").status_code == 302,
        )
        client.login(username="smoke-admin", password="SmokePass123!")
        check("Admin dashboard loads for staff", client.get("/attendance/admin-dashboard/").status_code == 200)
        check("Monthly report loads for staff", client.get("/attendance/report/").status_code == 200)
        check("Audit log loads for staff", client.get("/attendance/audit-log/").status_code == 200)
    finally:
        runner.teardown_databases(old_config)

    print()
    if failures:
        print(f"Smoke test: {len(failures)} FAILING check(s).")
        return 1
    print("Smoke test: all checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
