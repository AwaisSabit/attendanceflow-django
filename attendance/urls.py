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
]
