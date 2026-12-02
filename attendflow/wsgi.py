"""WSGI config for AttendFlow."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "attendflow.settings")

application = get_wsgi_application()
