"""Attendance records: one row per employee per day."""
from datetime import timedelta

from django.conf import settings
from django.db import models


def selfie_path(instance, filename):
    return (
        f"selfies/{instance.date:%Y-%m-%d}/{instance.employee.username}/{filename}"
    )


class AttendanceRecord(models.Model):
    """One day of attendance for one employee."""

    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_records"
    )
    date = models.DateField()
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    check_in_latitude = models.FloatField(null=True, blank=True)
    check_in_longitude = models.FloatField(null=True, blank=True)
    check_out_latitude = models.FloatField(null=True, blank=True)
    check_out_longitude = models.FloatField(null=True, blank=True)
    check_in_selfie = models.ImageField(upload_to=selfie_path, blank=True, null=True)
    check_out_selfie = models.ImageField(upload_to=selfie_path, blank=True, null=True)
    is_late = models.BooleanField(default=False)
    early_leave = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "employee__username"]
        unique_together = ("employee", "date")

    def __str__(self):
        return f"{self.employee.username} — {self.date}"

    @property
    def is_checked_in(self):
        return self.check_in is not None

    @property
    def is_checked_out(self):
        return self.check_out is not None

    @property
    def working_hours(self):
        """Hours worked today, or None until check-out."""
        if not (self.check_in and self.check_out):
            return None
        seconds = (self.check_out - self.check_in).total_seconds()
        return round(seconds / 3600, 2)

    @property
    def overtime(self):
        """Hours past the office end time, or 0."""
        if not self.check_out:
            return 0
        from .services import office_end_datetime

        end = office_end_datetime(self.date)
        if self.check_out > end:
            return round((self.check_out - end).total_seconds() / 3600, 2)
        return 0

    @property
    def status(self):
        if self.check_in and self.check_out:
            return "present"
        if self.check_in:
            return "checked in"
        return "absent"
