"""Per-attempt checks for marking attendance.

Each check returns ``(ok, reason)`` where reason is a short human message
(or None when the check passed). Denied attempts are logged by the caller
with the reason.
"""
from .utils import get_client_ip, is_company_wifi, is_inside_geofence


def validate_wifi(request):
    """The WiFi gate: the request must come from a company network."""
    if is_company_wifi(request):
        return True, None
    return False, "not on company WiFi"


def validate_location(latitude, longitude):
    """The geofence: the employee's GPS must be inside the office radius."""
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return False, "location not provided"
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return False, "location not valid"
    if is_inside_geofence(lat, lon):
        return True, None
    return False, "outside the office location"


def client_ip(request):
    return get_client_ip(request)
