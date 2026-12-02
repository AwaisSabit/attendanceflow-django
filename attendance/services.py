"""Office-hours helpers used by attendance rules."""
from datetime import datetime, time

from django.conf import settings
from django.utils import timezone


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
