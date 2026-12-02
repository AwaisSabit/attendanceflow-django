"""Model tests for employees and attendance."""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from accounts.models import Department, EmployeeProfile
from attendance.models import AttendanceRecord, Holiday, LeaveRequest


class EmployeeModelTests(TestCase):
    def test_department_str(self):
        dept = Department.objects.create(name="Kitchen")
        self.assertEqual(str(dept), "Kitchen")

    def test_profile_created_with_employee_id(self):
        user = User.objects.create_user("ali", first_name="Ali", last_name="Khan")
        profile = EmployeeProfile.objects.create(user=user, employee_id="EMP-0001")
        self.assertEqual(str(profile), "EMP-0001 — Ali Khan")
        self.assertTrue(profile.is_active_employee)

    def test_employee_id_must_be_unique(self):
        user1 = User.objects.create_user("u1")
        user2 = User.objects.create_user("u2")
        EmployeeProfile.objects.create(user=user1, employee_id="EMP-0001")
        with self.assertRaises(IntegrityError):
            EmployeeProfile.objects.create(user=user2, employee_id="EMP-0001")

    def test_one_profile_per_user(self):
        user = User.objects.create_user("u3")
        EmployeeProfile.objects.create(user=user, employee_id="EMP-0002")
        with self.assertRaises(IntegrityError):
            EmployeeProfile.objects.create(user=user, employee_id="EMP-0003")


class AttendanceRecordModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("emp")
        self.today = timezone.localdate()

    def test_working_hours(self):
        now = timezone.now()
        record = AttendanceRecord.objects.create(
            employee=self.user, date=self.today,
            check_in=now - timedelta(hours=8), check_out=now,
        )
        self.assertEqual(record.working_hours, 8.0)

    def test_working_hours_none_before_checkout(self):
        record = AttendanceRecord.objects.create(
            employee=self.user, date=self.today, check_in=timezone.now()
        )
        self.assertIsNone(record.working_hours)

    def test_status_present_and_checked_in(self):
        now = timezone.now()
        record = AttendanceRecord.objects.create(
            employee=self.user, date=self.today,
            check_in=now - timedelta(hours=2), check_out=now,
        )
        self.assertEqual(record.status, "present")
        record.check_out = None
        record.save()
        self.assertEqual(record.status, "checked in")

    def test_one_record_per_employee_per_day(self):
        AttendanceRecord.objects.create(employee=self.user, date=self.today)
        with self.assertRaises(IntegrityError):
            AttendanceRecord.objects.create(employee=self.user, date=self.today)

    def test_overtime_after_office_end(self):
        record = AttendanceRecord.objects.create(
            employee=self.user, date=self.today,
            check_in=timezone.make_aware(timezone.datetime.combine(self.today, timezone.datetime.min.time().replace(hour=9))),
            check_out=timezone.make_aware(timezone.datetime.combine(self.today, timezone.datetime.min.time().replace(hour=20))),
        )
        self.assertEqual(record.overtime, 2.0)


class LeaveAndHolidayModelTests(TestCase):
    def test_leave_days_count(self):
        user = User.objects.create_user("emp")
        leave = LeaveRequest.objects.create(
            employee=user, start_date=date(2026, 12, 7), end_date=date(2026, 12, 9),
            reason="Trip",
        )
        self.assertEqual(leave.days, 3)
        self.assertTrue(leave.covers(date(2026, 12, 8)))
        self.assertFalse(leave.covers(date(2026, 12, 10)))
        self.assertEqual(leave.status, LeaveRequest.STATUS_PENDING)

    def test_holiday_str(self):
        holiday = Holiday.objects.create(date=date(2026, 12, 25), name="Christmas Day")
        self.assertEqual(str(holiday), "2026-12-25 — Christmas Day")
