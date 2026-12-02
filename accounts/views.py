from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import EmployeeRegistrationForm


def register(request):
    if request.user.is_authenticated:
        return redirect("attendance:dashboard")
    if request.method == "POST":
        form = EmployeeRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created. Please log in.")
            return redirect("accounts:login")
    else:
        form = EmployeeRegistrationForm()
    return render(request, "accounts/register.html", {"form": form})


class EmployeeLoginView(LoginView):
    template_name = "accounts/login.html"


class EmployeeLogoutView(LogoutView):
    next_page = reverse_lazy("home")
