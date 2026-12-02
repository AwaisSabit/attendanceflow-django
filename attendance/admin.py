from django.contrib import admin

from .models import AttendanceAttempt, AttendanceRecord, Holiday, LeaveRequest


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("employee", "date", "check_in", "check_out", "is_late", "early_leave")
    list_filter = ("date", "is_late", "early_leave")
    search_fields = ("employee__username", "employee__first_name", "employee__last_name")
    date_hierarchy = "date"


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("employee", "start_date", "end_date", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("employee__username",)


@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ("date", "name")
    date_hierarchy = "date"


@admin.register(AttendanceAttempt)
class AttendanceAttemptAdmin(admin.ModelAdmin):
    list_display = ("employee", "action", "attempted_at", "success", "reason", "client_ip")
    list_filter = ("success", "action", "attempted_at")
    search_fields = ("employee__username", "reason", "client_ip")
    date_hierarchy = "attempted_at"
