from django.contrib import admin

from .models import Department, EmployeeProfile


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ("employee_id", "user", "department", "job_title", "is_active_employee")
    list_filter = ("department", "is_active_employee")
    search_fields = ("employee_id", "user__username", "user__first_name", "user__last_name")
