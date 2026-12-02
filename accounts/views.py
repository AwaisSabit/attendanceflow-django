from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render
from django.urls import reverse_lazy


def register(request):
    return render(request, "accounts/register.html")


class EmployeeLoginView(LoginView):
    template_name = "accounts/login.html"


class EmployeeLogoutView(LogoutView):
    next_page = reverse_lazy("home")
