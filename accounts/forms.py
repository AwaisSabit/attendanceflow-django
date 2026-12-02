from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Department, EmployeeProfile


class EmployeeRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=30)
    last_name = forms.CharField(max_length=30)
    email = forms.EmailField(required=True)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)
    job_title = forms.CharField(max_length=100, required=False)
    phone = forms.CharField(max_length=20, required=False)
    photo = forms.ImageField(required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            count = EmployeeProfile.objects.count() + 1
            EmployeeProfile.objects.create(
                user=user,
                employee_id=f"EMP-{count:04d}",
                department=self.cleaned_data.get("department"),
                job_title=self.cleaned_data.get("job_title", ""),
                phone=self.cleaned_data.get("phone", ""),
                photo=self.cleaned_data.get("photo"),
            )
        return user


class EmployeeEditForm(forms.ModelForm):
    """Admin edit form for an employee profile."""

    class Meta:
        model = EmployeeProfile
        fields = ("employee_id", "department", "job_title", "phone", "photo", "date_joined", "is_active_employee")
