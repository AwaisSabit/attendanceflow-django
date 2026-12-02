"""Django settings for AttendFlow."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("ATTENDFLOW_SECRET_KEY", "django-insecure-dev-only-change-me")
DEBUG = os.environ.get("ATTENDFLOW_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ATTENDFLOW_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "attendance",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "attendflow.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "attendflow.wsgi.application"

DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL:
    # Postgres via DATABASE_URL, e.g. postgres://user:pass@localhost:5432/attendflow
    import urllib.parse

    parsed = urllib.parse.urlparse(DATABASE_URL)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": parsed.path.lstrip("/"),
            "USER": parsed.username,
            "PASSWORD": parsed.password,
            "HOST": parsed.hostname or "",
            "PORT": parsed.port or "",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "attendance:dashboard"
LOGOUT_REDIRECT_URL = "home"

# Production hardening — only when DEBUG is off.
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"

# --- AttendFlow settings ---
# Company WiFi networks (comma-separated CIDRs). Default is a documented
# example only — the admin MUST set the real office range.
COMPANY_NETWORKS = [
    n.strip()
    for n in os.environ.get("ATTENDFLOW_NETWORKS", "192.168.1.0/24").split(",")
    if n.strip()
]

# Office location (Lahore defaults) and geofence radius in metres.
OFFICE_LAT = float(os.environ.get("ATTENDFLOW_OFFICE_LAT", "31.5204"))
OFFICE_LON = float(os.environ.get("ATTENDFLOW_OFFICE_LON", "74.3587"))
GEOFENCE_METERS = float(os.environ.get("ATTENDFLOW_GEOFENCE_METERS", "200"))

# Office hours (24-hour HH:MM) and late grace period in minutes.
OFFICE_START = os.environ.get("ATTENDFLOW_OFFICE_START", "09:00")
OFFICE_END = os.environ.get("ATTENDFLOW_OFFICE_END", "18:00")
LATE_GRACE_MINUTES = int(os.environ.get("ATTENDFLOW_LATE_GRACE_MINUTES", "15"))
