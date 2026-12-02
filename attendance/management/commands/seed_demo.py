"""Seed demo data for AttendFlow.

Creates demo departments, employees (login ``demo-employee`` /
``DemoPass123!``), a staff admin (``demo-admin`` / ``DemoPass123!``), a few
past attendance records, a holiday and a leave request. Dev only — never
run against a real company database.

To mark attendance on your own machine, the WiFi gate needs your address in
the company networks, e.g.::

    ATTENDFLOW_NETWORKS=127.0.0.1/32,192.168.1.0/24 python manage.py runserver
"""
from datetime import time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Department, EmployeeProfile
from attendance.models import AttendanceRecord, Holiday, LeaveRequest


class Command(BaseCommand):
    help = "Create demo employees, records, a holiday and a leave request."

    def handle(self, *args, **options):
        today = timezone.localdate()
        kitchen, _ = Department.objects.get_or_create(name="Kitchen")
        office, _ = Department.objects.get_or_create(name="Office")

        admin, created = User.objects.get_or_create(
            username="demo-admin",
            defaults={"first_name": "Demo", "last_name": "Admin", "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password("DemoPass123!")
            admin.save()
            self.stdout.write("Created admin demo-admin / DemoPass123!")

        demo, created = User.objects.get_or_create(
            username="demo-employee",
            defaults={"first_name": "Demo", "last_name": "Employee", "email": "demo@example.com"},
        )
        if created:
            demo.set_password("DemoPass123!")
            demo.save()
        EmployeeProfile.objects.get_or_create(
            user=demo,
            defaults={"employee_id": "EMP-0001", "department": kitchen, "job_title": "Cook"},
        )

        sara, created = User.objects.get_or_create(
            username="demo-sara",
            defaults={"first_name": "Sara", "last_name": "Khan", "email": "sara@example.com"},
        )
        if created:
            sara.set_password("DemoPass123!")
            sara.save()
        EmployeeProfile.objects.get_or_create(
            user=sara,
            defaults={"employee_id": "EMP-0002", "department": office, "job_title": "Manager"},
        )

        # Past records: demo-employee present the last 3 working days.
        made = 0
        day = today - timedelta(days=1)
        while made < 3:
            if day.weekday() < 5:
                record, record_created = AttendanceRecord.objects.get_or_create(
                    employee=demo, date=day
                )
                if record_created:
                    check_in = timezone.make_aware(
                        timezone.datetime.combine(day, time(9, 2))
                    )
                    check_out = timezone.make_aware(
                        timezone.datetime.combine(day, time(18, 5))
                    )
                    record.check_in = check_in
                    record.check_out = check_out
                    record.is_late = False
                    record.save()
                    made += 1
            day -= timedelta(days=1)

        Holiday.objects.get_or_create(date=today + timedelta(days=30), defaults={"name": "Demo Holiday"})
        LeaveRequest.objects.get_or_create(
            employee=sara,
            start_date=today + timedelta(days=7),
            end_date=today + timedelta(days=8),
            defaults={"reason": "Family event", "status": LeaveRequest.STATUS_PENDING},
        )
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("Employee login: demo-employee / DemoPass123!")
        self.stdout.write("Admin login: demo-admin / DemoPass123!")
        self.stdout.write("Run the server with ATTENDFLOW_NETWORKS=127.0.0.1/32,192.168.1.0/24 to mark attendance locally.")
