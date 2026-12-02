"""Tests for monthly reports, the admin dashboard and CSV export."""
from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from attendance.models import AttendanceRecord, Holiday, LeaveRequest
from attendance.services import monthly_report, monthly_summary


def make_record(user, day, check_in_hour=9, check_out_hour=18):
    record = AttendanceRecord.objects.create(employee=user, date=day)
    record.check_in = timezone.make_aware(timezone.datetime.combine(day, time(check_in_hour, 0)))
    record.check_out = timezone.make_aware(timezone.datetime.combine(day, time(check_out_hour, 0)))
    record.is_late = check_in_hour >= 10
    record.save()
    return record


class ReportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("emp", password="StrongPass123!")
        self.admin = User.objects.create_user("boss", password="StrongPass123!", is_staff=True)
        self.day = date(2026, 12, 1)  # a Tuesday

    def test_monthly_summary_counts(self):
        make_record(self.user, self.day, 9, 18)
        summary = monthly_summary(self.user, 2026, 12)
        self.assertEqual(summary["present"], 1)
        self.assertEqual(summary["total_hours"], 9.0)

    def test_monthly_report_row(self):
        make_record(self.user, self.day, 9, 20)
        rows = monthly_report(2026, 12)
        row = [r for r in rows if r["employee"] == self.user][0]
        self.assertEqual(row["present"], 1)
        self.assertEqual(row["total_hours"], 11.0)
        self.assertEqual(row["overtime_hours"], 2.0)

    def test_approved_leave_not_absent(self):
        LeaveRequest.objects.create(
            employee=self.user, start_date=self.day, end_date=date(2026, 12, 2),
            reason="Trip", status=LeaveRequest.STATUS_APPROVED,
        )
        summary = monthly_summary(self.user, 2026, 12)
        self.assertEqual(summary["leave_days"], 2)
        self.assertEqual(summary["absent"], 0)

    def test_holiday_not_absent(self):
        Holiday.objects.create(date=self.day, name="Test Holiday")
        Holiday.objects.create(date=date(2026, 12, 2), name="Test Holiday 2")
        summary = monthly_summary(self.user, 2026, 12)
        self.assertEqual(summary["holiday_days"], 2)
        self.assertEqual(summary["absent"], 0)

    def test_report_page_requires_staff(self):
        self.client.login(username="emp", password="StrongPass123!")
        self.assertEqual(self.client.get("/attendance/report/").status_code, 302)
        self.client.login(username="boss", password="StrongPass123!")
        self.assertEqual(self.client.get("/attendance/report/?year=2026&month=12").status_code, 200)

    def test_csv_export(self):
        make_record(self.user, self.day, 9, 18)
        self.client.login(username="boss", password="StrongPass123!")
        response = self.client.get("/attendance/report/export.csv?year=2026&month=12")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        content = response.content.decode()
        self.assertIn("Employee,Employee ID,Present days", content)
        self.assertIn("emp", content)
        self.assertIn("9.0", content)

    def test_csv_export_requires_staff(self):
        self.client.login(username="emp", password="StrongPass123!")
        self.assertEqual(
            self.client.get("/attendance/report/export.csv?year=2026&month=12").status_code, 302
        )

    def test_admin_dashboard_lists(self):
        make_record(self.user, self.day, 9, 18)
        self.client.login(username="boss", password="StrongPass123!")
        response = self.client.get("/attendance/admin-dashboard/")
        self.assertEqual(response.status_code, 200)
