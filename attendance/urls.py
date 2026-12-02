from django.urls import path

from . import views

app_name = "attendance"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("mark/", views.mark_attendance, name="mark"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-dashboard/employee/<int:user_id>/", views.admin_employee_detail, name="admin_employee"),
    path("report/", views.monthly_report_view, name="monthly_report"),
    path("report/export.csv", views.export_monthly_csv, name="report_csv"),
    path("leave/request/", views.request_leave, name="request_leave"),
    path("leave/mine/", views.my_leave, name="my_leave"),
    path("leave/admin/", views.admin_leave_list, name="admin_leave"),
    path("leave/admin/<int:leave_id>/decide/", views.decide_leave, name="decide_leave"),
    path("calendar/", views.office_calendar, name="calendar"),
    path("holidays/", views.manage_holidays, name="manage_holidays"),
    path("audit-log/", views.audit_log, name="audit_log"),
    path("admin/employees/", views.admin_employees, name="admin_employees"),
    path("admin/employees/<int:user_id>/edit/", views.admin_employee_edit, name="admin_employee_edit"),
    path("admin/settings/", views.admin_settings, name="admin_settings"),
]
