"""Office-hours helpers used by attendance rules."""
from datetime import datetime, time

from django.conf import settings
from django.db import IntegrityError
from django.utils import timezone

from .models import AttendanceRecord, Holiday, LeaveRequest


def get_today_record(user):
    """Today's record for an employee, creating it if it does not exist.

    The (employee, date) unique constraint is the duplicate guard: even if
    two requests race, only one row can exist for the day.
    """
    today = timezone.localdate()
    try:
        record, _created = AttendanceRecord.objects.get_or_create(
            employee=user, date=today
        )
    except IntegrityError:
        record = AttendanceRecord.objects.get(employee=user, date=today)
    return record


def record_for_day(user, date):
    return AttendanceRecord.objects.filter(employee=user, date=date).first()


def daily_summary(date):
    """Counts for one day: present, late, checked-in, and total records."""
    records = AttendanceRecord.objects.filter(date=date)
    return {
        "date": date,
        "total": records.count(),
        "present": records.filter(check_in__isnull=False, check_out__isnull=False).count(),
        "checked_in": records.filter(check_in__isnull=False, check_out__isnull=True).count(),
        "late": records.filter(is_late=True).count(),
        "early_leave": records.filter(early_leave=True).count(),
    }


def monthly_summary(user, year, month):
    """One employee's month: present / late / absent days and total hours.

    Absent counts working days (Monday–Friday) in the month so far that have
    no completed record. Leave and holidays are excluded once those exist.
    """
    import calendar
    from datetime import date

    today = timezone.localdate()
    records = AttendanceRecord.objects.filter(
        employee=user, date__year=year, date__month=month
    )
    present = records.filter(check_in__isnull=False, check_out__isnull=False).count()
    late = records.filter(is_late=True).count()
    checked_in = records.filter(check_in__isnull=False, check_out__isnull=True).count()
    total_hours = sum(r.working_hours or 0 for r in records)

    last_day = calendar.monthrange(year, month)[1]
    end_day = min(last_day, today.day) if (year, month) == (today.year, today.month) else last_day
    working_days = sum(
        1
        for day in range(1, end_day + 1)
        if date(year, month, day).weekday() < 5
    )
    holiday_days = sum(
        1
        for day in range(1, end_day + 1)
        if date(year, month, day).weekday() < 5
        and Holiday.objects.filter(date=date(year, month, day)).exists()
    )
    leave_days = 0
    for leave in LeaveRequest.objects.filter(
        employee=user, status=LeaveRequest.STATUS_APPROVED
    ):
        for day in range(1, end_day + 1):
            d = date(year, month, day)
            if d.weekday() < 5 and leave.covers(d):
                leave_days += 1
    absent = max(working_days - present - checked_in - leave_days - holiday_days, 0)
    return {
        "year": year,
        "month": month,
        "present": present,
        "late": late,
        "checked_in": checked_in,
        "absent": absent,
        "leave_days": leave_days,
        "holiday_days": holiday_days,
        "total_hours": round(total_hours, 2),
    }


def monthly_summary_all(year, month):
    """Whole-company monthly totals."""
    from django.contrib.auth.models import User

    employees = User.objects.filter(is_active=True, is_staff=False)
    total_present = total_late = total_hours = 0
    for employee in employees:
        summary = monthly_summary(employee, year, month)
        total_present += summary["present"]
        total_late += summary["late"]
        total_hours += summary["total_hours"]
    return {
        "year": year,
        "month": month,
        "employees": employees.count(),
        "present": total_present,
        "late": total_late,
        "total_hours": round(total_hours, 2),
    }


def monthly_report(year, month):
    """One row per employee for the month: days, hours and overtime."""
    from django.contrib.auth.models import User

    rows = []
    for employee in User.objects.filter(is_active=True, is_staff=False).order_by("username"):
        summary = monthly_summary(employee, year, month)
        records = AttendanceRecord.objects.filter(
            employee=employee, date__year=year, date__month=month
        )
        overtime = sum(r.overtime for r in records)
        rows.append(
            {
                "employee": employee,
                "present": summary["present"],
                "late": summary["late"],
                "absent": summary["absent"],
                "total_hours": summary["total_hours"],
                "overtime_hours": round(overtime, 2),
            }
        )
    return rows



def _parse_hhmm(value):
    hours, minutes = value.split(":")
    return time(int(hours), int(minutes))


def office_start_time():
    return _parse_hhmm(settings.OFFICE_START)


def office_end_time():
    return _parse_hhmm(settings.OFFICE_END)


def office_start_datetime(date):
    return timezone.make_aware(datetime.combine(date, office_start_time()))


def office_end_datetime(date):
    return timezone.make_aware(datetime.combine(date, office_end_time()))


def is_late(check_in_dt):
    """Late when check-in is after start time plus the grace period."""
    from datetime import timedelta

    deadline = office_start_datetime(check_in_dt.date()) + timedelta(
        minutes=settings.LATE_GRACE_MINUTES
    )
    return check_in_dt > deadline


def is_early_leave(check_out_dt):
    """Early leave when check-out is before the office end time."""
    return check_out_dt < office_end_datetime(check_out_dt.date())
