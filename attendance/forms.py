from django import forms


class MarkAttendanceForm(forms.Form):
    ACTION_CHOICES = (("check_in", "Check in"), ("check_out", "Check out"))

    action = forms.ChoiceField(choices=ACTION_CHOICES, widget=forms.HiddenInput())
    latitude = forms.FloatField(widget=forms.HiddenInput())
    longitude = forms.FloatField(widget=forms.HiddenInput())
    selfie = forms.CharField(widget=forms.HiddenInput(), help_text="Data URL from the camera")
