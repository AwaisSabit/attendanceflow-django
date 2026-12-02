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


class LeaveRequest(models.Model):
    """An employee asks for days off; an admin approves or rejects."""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
    )

    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leave_requests"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_leave_requests",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee.username}: {self.start_date} to {self.end_date} ({self.status})"

    @property
    def days(self):
        return (self.end_date - self.start_date).days + 1

    def covers(self, date):
        return self.start_date <= date <= self.end_date



class Holiday(models.Model):
    """An office holiday, managed by the admin. Holidays are not absent days."""

    date = models.DateField(unique=True)
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return f"{self.date} — {self.name}"


class AttendanceAttempt(models.Model):
    """Audit log: every mark attempt, success or denial."""

    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_attempts"
    )
    action = models.CharField(max_length=10, choices=(("check_in", "Check in"), ("check_out", "Check out")))
    attempted_at = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=False)
    reason = models.CharField(max_length=200, blank=True)
    client_ip = models.GenericIPAddressField(null=True, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["-attempted_at"]

    def __str__(self):
        outcome = "ok" if self.success else f"denied: {self.reason}"
        return f"{self.employee.username} {self.action} at {self.attempted_at:%Y-%m-%d %H:%M} — {outcome}"
