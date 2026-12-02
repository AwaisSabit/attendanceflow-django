"""Check-in / check-out rules.

- One check-in and one check-out per employee per day.
- Check-out needs a check-in first.
- Late flag: check-in after office start + grace period (15 min by default).
- Early-leave flag: check-out before office end.
- Overtime: check-out after office end (shown on the record, see model).
"""
from django.utils import timezone

from .models import AttendanceRecord
from .services import is_early_leave, is_late


def today_record(user):
    return AttendanceRecord.objects.filter(
        employee=user, date=timezone.localdate()
    ).first()


def can_check_in(user):
    record = today_record(user)
    if record and record.check_in:
        return False, "You have already checked in today."
    return True, None


def can_check_out(user):
    record = today_record(user)
    if not record or not record.check_in:
        return False, "You need to check in before you can check out."
    if record.check_out:
        return False, "You have already checked out today."
    return True, None


def mark_check_in(user, latitude, longitude, selfie_file):
    """Create or update today's record with a check-in. Returns the record."""
    ok, reason = can_check_in(user)
    if not ok:
        raise ValueError(reason)
    now = timezone.now()
    record = today_record(user) or AttendanceRecord(
        employee=user, date=timezone.localdate()
    )
    record.check_in = now
    record.check_in_latitude = latitude
    record.check_in_longitude = longitude
    record.check_in_selfie = selfie_file
    record.is_late = is_late(now)
    record.save()
    return record


def mark_check_out(user, latitude, longitude, selfie_file):
    """Fill in today's record with a check-out. Returns the record."""
    ok, reason = can_check_out(user)
    if not ok:
        raise ValueError(reason)
    now = timezone.now()
    record = today_record(user)
    record.check_out = now
    record.check_out_latitude = latitude
    record.check_out_longitude = longitude
    record.check_out_selfie = selfie_file
    record.early_leave = is_early_leave(now)
    record.save()
    return record
