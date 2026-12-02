"""Decode a camera selfie sent as a data URL into a Django file."""
import base64
import uuid

from django.core.files.base import ContentFile


def decode_selfie(data_url):
    """Return a ContentFile for a ``data:image/...;base64,...`` URL, or None."""
    if not data_url or not data_url.startswith("data:image/"):
        return None
    try:
        header, encoded = data_url.split(",", 1)
        mime = header.split(";")[0].split(":")[1]
        ext = mime.split("/")[1].replace("jpeg", "jpg")
        return ContentFile(base64.b64decode(encoded), name=f"selfie-{uuid.uuid4().hex}.{ext}")
    except (ValueError, IndexError):
        return None
