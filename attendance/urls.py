from django.urls import path

from . import views

app_name = "attendance"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("mark/", views.mark_attendance, name="mark"),
]
