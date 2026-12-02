"""ASGI config for AttendFlow."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "attendflow.settings")

application = get_asgi_application()
