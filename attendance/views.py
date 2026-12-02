from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from datetime import timedelta

from django.utils import timezone

from .checks import client_ip, validate_location, validate_wifi
from .face import validate_selfie_face
from .forms import LeaveRequestForm, MarkAttendanceForm
from .models import AttendanceAttempt, AttendanceRecord, LeaveRequest
from .rules import mark_check_in, mark_check_out
from .selfie import decode_selfie
from .services import monthly_report, monthly_summary, monthly_summary_all, record_for_day


def home(request):
    return render(request, "home.html")


@login_required
def dashboard(request):
    today = timezone.localdate()
    record = record_for_day(request.user, today)
    summary = monthly_summary(request.user, today.year, today.month)
    history = AttendanceRecord.objects.filter(employee=request.user).order_by("-date")[:30]
    return render(
        request,
        "attendance/dashboard.html",
        {"record": record, "summary": summary, "history": history, "today": today},
    )



def log_attempt(request, action, success, reason="", latitude=None, longitude=None):
    """Write one audit-log row for a mark attempt."""
    AttendanceAttempt.objects.create(
        employee=request.user,
        action=action or "check_in",
        success=success,
        reason=reason,
        client_ip=client_ip(request) or None,
        latitude=latitude,
        longitude=longitude,
    )


@login_required
def mark_attendance(request):
    """Mark check-in or check-out. WiFi gate first, then geofence, then selfie."""
    today = timezone.localdate()
    record = AttendanceRecord.objects.filter(employee=request.user, date=today).first()

    if request.method == "POST":
        form = MarkAttendanceForm(request.POST)
        if not form.is_valid():
            log_attempt(request, request.POST.get("action"), False, "form not valid")
            messages.error(request, "Please allow location access and take a selfie first.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        wifi_ok, wifi_reason = validate_wifi(request)
        if not wifi_ok:
            log_attempt(request, form.cleaned_data["action"], False, wifi_reason,
                        form.cleaned_data["latitude"], form.cleaned_data["longitude"])
            messages.error(request, f"Attendance denied: {wifi_reason}.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        loc_ok, loc_reason = validate_location(
            form.cleaned_data["latitude"], form.cleaned_data["longitude"]
        )
        if not loc_ok:
            log_attempt(request, form.cleaned_data["action"], False, loc_reason,
                        form.cleaned_data["latitude"], form.cleaned_data["longitude"])
            messages.error(request, f"Attendance denied: {loc_reason}.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        selfie_file = decode_selfie(form.cleaned_data["selfie"])
        if selfie_file is None:
            log_attempt(request, form.cleaned_data["action"], False, "no selfie captured")
            messages.error(request, "Attendance denied: no selfie was captured.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        face_ok, face_reason = validate_selfie_face(selfie_file)
        if not face_ok:
            log_attempt(request, form.cleaned_data["action"], False, face_reason,
                        form.cleaned_data["latitude"], form.cleaned_data["longitude"])
            messages.error(request, f"Attendance denied: {face_reason}.")
            return render(request, "attendance/mark.html", {"form": form, "record": record})

        action = form.cleaned_data["action"]
        lat = form.cleaned_data["latitude"]
        lon = form.cleaned_data["longitude"]

        try:
            if action == "check_in":
                record = mark_check_in(request.user, lat, lon, selfie_file)
                messages.success(
                    request,
                    "Checked in at " + record.check_in.strftime("%H:%M")
                    + (" — marked late." if record.is_late else "."),
                )
            else:
                record = mark_check_out(request.user, lat, lon, selfie_file)
                messages.success(
                    request,
                    "Checked out at " + record.check_out.strftime("%H:%M")
                    + (" — marked as early leave." if record.early_leave else "."),
                )
        except ValueError as exc:
            log_attempt(request, action, False, str(exc), lat, lon)
            messages.error(request, str(exc))
            return redirect("attendance:dashboard")
        log_attempt(request, action, True, "", lat, lon)
        return redirect("attendance:dashboard")

    form = MarkAttendanceForm(initial={"action": "check_in"})
    return render(request, "attendance/mark.html", {"form": form, "record": record})


@staff_member_required
def admin_dashboard(request):
    """Who is in, who is late, and who is absent today."""
    today = timezone.localdate()
    records = AttendanceRecord.objects.filter(date=today).select_related("employee")
    in_today = records.filter(check_in__isnull=False, check_out__isnull=True)
    out_today = records.filter(check_out__isnull=False)
    late_today = records.filter(is_late=True)
    checked_in_ids = set(records.values_list("employee_id", flat=True))
    absent = User.objects.filter(is_active=True, is_staff=False).exclude(id__in=checked_in_ids)
    summary = monthly_summary_all(today.year, today.month)
    return render(
        request,
        "attendance/admin_dashboard.html",
        {
            "today": today,
            "in_today": in_today,
            "out_today": out_today,
            "late_today": late_today,
            "absent": absent,
            "summary": summary,
        },
    )


@staff_member_required
def admin_employee_detail(request, user_id):
    """One employee: profile photo next to today's selfie for eyeballing."""
    employee = get_object_or_404(User, id=user_id)
    today = timezone.localdate()
    record = record_for_day(employee, today)
    history = AttendanceRecord.objects.filter(employee=employee).order_by("-date")[:30]
    summary = monthly_summary(employee, today.year, today.month)
    return render(
        request,
        "attendance/admin_employee_detail.html",
        {"employee": employee, "record": record, "history": history, "summary": summary, "today": today},
    )


@staff_member_required
def export_monthly_csv(request):
    """Download the monthly report as a CSV file."""
    import csv

    from django.http import HttpResponse

    today = timezone.localdate()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
    except ValueError:
        year, month = today.year, today.month
    if not 1 <= month <= 12:
        month = today.month

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="attendflow-{year}-{month:02d}.csv"'
    writer = csv.writer(response)
    writer.writerow(["Employee", "Employee ID", "Present days", "Late days", "Absent days", "Total hours", "Overtime hours"])
    for row in monthly_report(year, month):
        employee = row["employee"]
        profile = getattr(employee, "profile", None)
        writer.writerow(
            [
                employee.get_full_name() or employee.username,
                profile.employee_id if profile else "",
                row["present"],
                row["late"],
                row["absent"],
                row["total_hours"],
                row["overtime_hours"],
            ]
        )
    return response


@staff_member_required
def monthly_report_view(request):
    """Monthly report: per-employee present / late / absent / hours / overtime."""
    today = timezone.localdate()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
    except ValueError:
        year, month = today.year, today.month
    if not 1 <= month <= 12:
        month = today.month
    rows = monthly_report(year, month)
    totals = monthly_summary_all(year, month)
    return render(
        request,
        "attendance/monthly_report.html",
        {"rows": rows, "year": year, "month": month, "totals": totals, "today": today},
    )



@login_required
def request_leave(request):
    """Employee asks for leave: dates plus a reason."""
    if request.method == "POST":
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.employee = request.user
            leave.save()
            messages.success(request, "Leave request submitted.")
            return redirect("attendance:my_leave")
    else:
        form = LeaveRequestForm()
    return render(request, "attendance/request_leave.html", {"form": form})


@login_required
def my_leave(request):
    leaves = LeaveRequest.objects.filter(employee=request.user).order_by("-created_at")
    return render(request, "attendance/my_leave.html", {"leaves": leaves})


@staff_member_required
def admin_leave_list(request):
    leaves = LeaveRequest.objects.select_related("employee").order_by("-created_at")
    return render(request, "attendance/admin_leave.html", {"leaves": leaves})


@staff_member_required
def decide_leave(request, leave_id):
    """Approve or reject a leave request."""
    leave = get_object_or_404(LeaveRequest, id=leave_id)
    decision = request.POST.get("decision")
    if decision in (LeaveRequest.STATUS_APPROVED, LeaveRequest.STATUS_REJECTED):
        leave.status = decision
        leave.decided_by = request.user
        leave.save()
        messages.success(request, f"Leave request {decision}.")
    return redirect("attendance:admin_leave")


@login_required
def office_calendar(request):
    """Month calendar: holidays, your leave, and your present days."""
    import calendar
    from datetime import date

    from .models import Holiday

    today = timezone.localdate()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
    except ValueError:
        year, month = today.year, today.month
    if not 1 <= month <= 12:
        month = today.month
    cal = calendar.Calendar()
    holidays = {h.date: h.name for h in Holiday.objects.filter(date__year=year, date__month=month)}
    leaves = LeaveRequest.objects.filter(
        employee=request.user, status=LeaveRequest.STATUS_APPROVED
    )
    leave_dates = set()
    for leave in leaves:
        day = leave.start_date
        while day <= leave.end_date:
            leave_dates.add(day)
            day += timedelta(days=1)
    present_dates = set(
        AttendanceRecord.objects.filter(
            employee=request.user, date__year=year, date__month=month,
            check_in__isnull=False,
        ).values_list("date", flat=True)
    )
    weeks = []
    for week in cal.monthdayscalendar(year, month):
        cells = []
        for day in week:
            if day == 0:
                cells.append({"day": 0})
                continue
            d = date(year, month, day)
            if d in holidays:
                status, label = "holiday", holidays[d]
            elif d in leave_dates:
                status, label = "leave", "Leave"
            elif d in present_dates:
                status, label = "present", "Present"
            else:
                status, label = "", ""
            cells.append({"day": day, "date": d, "status": status, "label": label})
        weeks.append(cells)
    return render(
        request,
        "attendance/calendar.html",
        {"year": year, "month": month, "weeks": weeks, "today": today},
    )


@staff_member_required
def manage_holidays(request):
    """Admin page for holidays: list them and add new ones."""
    from .forms import HolidayForm
    from .models import Holiday

    if request.method == "POST":
        form = HolidayForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Holiday added.")
            return redirect("attendance:manage_holidays")
    else:
        form = HolidayForm()
    holidays = Holiday.objects.order_by("date")
    return render(
        request, "attendance/manage_holidays.html", {"form": form, "holidays": holidays}
    )


@staff_member_required
def audit_log(request):
    """Every mark attempt, newest first, with denials and reasons."""
    attempts = AttendanceAttempt.objects.select_related("employee").order_by("-attempted_at")[:200]
    return render(request, "attendance/audit_log.html", {"attempts": attempts})


@staff_member_required
def admin_employees(request):
    """Admin page: every employee with department, status and profile link."""
    from accounts.models import EmployeeProfile

    profiles = EmployeeProfile.objects.select_related("user", "department").order_by("employee_id")
    return render(request, "attendance/admin_employees.html", {"profiles": profiles})


@staff_member_required
def admin_employee_edit(request, user_id):
    """Admin edits one employee's profile."""
    from accounts.forms import EmployeeEditForm
    from accounts.models import EmployeeProfile

    profile = get_object_or_404(EmployeeProfile, user_id=user_id)
    if request.method == "POST":
        form = EmployeeEditForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Employee updated.")
            return redirect("attendance:admin_employees")
    else:
        form = EmployeeEditForm(instance=profile)
    return render(
        request, "attendance/admin_employee_edit.html", {"form": form, "profile": profile}
    )


@staff_member_required
def admin_settings(request):
    """Read-only view of the attendance settings (they come from env vars)."""
    from django.conf import settings

    return render(
        request,
        "attendance/admin_settings.html",
        {
            "networks": settings.COMPANY_NETWORKS,
            "office_lat": settings.OFFICE_LAT,
            "office_lon": settings.OFFICE_LON,
            "geofence": settings.GEOFENCE_METERS,
            "office_start": settings.OFFICE_START,
            "office_end": settings.OFFICE_END,
            "grace": settings.LATE_GRACE_MINUTES,
        },
    )
