"""Office-hours helpers used by attendance rules."""
from datetime import datetime, time

from django.conf import settings
from django.db import IntegrityError
from django.utils import timezone

from .models import AttendanceRecord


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
