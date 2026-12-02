from django import forms

from .models import Holiday, LeaveRequest


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ("start_date", "end_date", "reason")
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            raise forms.ValidationError("The end date cannot be before the start date.")
        return cleaned


class MarkAttendanceForm(forms.Form):
    ACTION_CHOICES = (("check_in", "Check in"), ("check_out", "Check out"))

    action = forms.ChoiceField(choices=ACTION_CHOICES, widget=forms.HiddenInput())
    latitude = forms.FloatField(widget=forms.HiddenInput())
    longitude = forms.FloatField(widget=forms.HiddenInput())
    selfie = forms.CharField(widget=forms.HiddenInput(), help_text="Data URL from the camera")


class HolidayForm(forms.ModelForm):
    class Meta:
        model = Holiday
        fields = ("date", "name")
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}
