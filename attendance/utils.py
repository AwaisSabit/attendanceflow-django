"""Network helpers: the company WiFi gate and the office geofence.

Honest note: a browser cannot tell the server the WiFi network name (SSID).
The server can only see the network address the request came from, so the
WiFi gate checks the client IP against the company network ranges
(COMPANY_NETWORKS, from the ATTENDFLOW_NETWORKS env var). The admin must set
the real office range — the 192.168.1.0/24 default is only an example.
"""
import ipaddress
import math

from django.conf import settings


def get_client_ip(request):
    """Best-effort client IP, honouring X-Forwarded-For when behind a proxy."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def is_company_wifi(request, networks=None):
    """True when the request's IP falls inside one of the company networks."""
    networks = networks if networks is not None else settings.COMPANY_NETWORKS
    ip_text = get_client_ip(request)
    try:
        ip = ipaddress.ip_address(ip_text)
    except ValueError:
        return False
    for network_text in networks:
        try:
            network = ipaddress.ip_network(network_text, strict=False)
        except ValueError:
            continue
        if ip in network:
            return True
    return False


def haversine_meters(lat1, lon1, lat2, lon2):
    """Great-circle distance between two points, in metres."""
    radius = 6_371_000  # metres
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * radius * math.asin(math.sqrt(a))


def distance_from_office(lat, lon):
    """Distance in metres from the configured office location."""
    return haversine_meters(lat, lon, settings.OFFICE_LAT, settings.OFFICE_LON)


def is_inside_geofence(lat, lon, radius=None):
    """True when the point is within the office geofence radius."""
    radius = settings.GEOFENCE_METERS if radius is None else radius
    try:
        return distance_from_office(float(lat), float(lon)) <= radius
    except (TypeError, ValueError):
        return False
