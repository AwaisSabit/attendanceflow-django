from django.contrib import admin

from .models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("employee", "date", "check_in", "check_out", "is_late", "early_leave")
    list_filter = ("date", "is_late", "early_leave")
    search_fields = ("employee__username", "employee__first_name", "employee__last_name")
    date_hierarchy = "date"
