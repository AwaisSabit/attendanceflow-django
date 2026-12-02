from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from .checks import validate_location, validate_wifi
from .face import validate_selfie_face
from .forms import MarkAttendanceForm
from .models import AttendanceRecord
from .selfie import decode_selfie
from .services import is_early_leave, is_late


def home(request):
    return render(request, "home.html")


@login_required
def dashboard(request):
    return render(request, "attendance/dashboard.html", {})


@login_required
def mark_attendance(request):
    """Mark check-in or check-out. WiFi gate first, then geofence, then selfie."""
    today = timezone.localdate()
    record = AttendanceRecord.objects.filter(employee=request.user, date=today).first()

    if request.method == "POST":
        form = MarkAttendanceForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please allow location access and take a selfie first.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        wifi_ok, wifi_reason = validate_wifi(request)
        if not wifi_ok:
            messages.error(request, f"Attendance denied: {wifi_reason}.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        loc_ok, loc_reason = validate_location(
            form.cleaned_data["latitude"], form.cleaned_data["longitude"]
        )
        if not loc_ok:
            messages.error(request, f"Attendance denied: {loc_reason}.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        selfie_file = decode_selfie(form.cleaned_data["selfie"])
        if selfie_file is None:
            messages.error(request, "Attendance denied: no selfie was captured.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        face_ok, face_reason = validate_selfie_face(selfie_file)
        if not face_ok:
            messages.error(request, f"Attendance denied: {face_reason}.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        action = form.cleaned_data["action"]
        now = timezone.now()
        lat = form.cleaned_data["latitude"]
        lon = form.cleaned_data["longitude"]

        if action == "check_in":
            if record and record.check_in:
                messages.error(request, "You have already checked in today.")
                return redirect("attendance:dashboard")
            record = record or AttendanceRecord(employee=request.user, date=today)
            record.check_in = now
            record.check_in_latitude = lat
            record.check_in_longitude = lon
            record.check_in_selfie = selfie_file
            record.is_late = is_late(now)
            record.save()
            messages.success(
                request,
                "Checked in at " + now.strftime("%H:%M") + (" — marked late." if record.is_late else "."),
            )
        else:
            if not record or not record.check_in:
                messages.error(request, "You need to check in before you can check out.")
                return redirect("attendance:dashboard")
            if record.check_out:
                messages.error(request, "You have already checked out today.")
                return redirect("attendance:dashboard")
            record.check_out = now
            record.check_out_latitude = lat
            record.check_out_longitude = lon
            record.check_out_selfie = selfie_file
            record.early_leave = is_early_leave(now)
            record.save()
            messages.success(
                request,
                "Checked out at " + now.strftime("%H:%M") + (" — marked as early leave." if record.early_leave else "."),
            )
        return redirect("attendance:dashboard")

    form = MarkAttendanceForm(initial={"action": "check_in"})
    return render(request, "attendance/mark.html", {"form": form, "record": record})
