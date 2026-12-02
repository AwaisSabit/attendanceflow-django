"""Face check for selfies, using OpenCV Haar cascades.

This confirms that a face is visible in the photo. It is NOT liveness
detection and it is NOT identity matching: a printed photo of a face could
still pass. The admin eyeballs the selfie against the registered profile
photo on the admin dashboard.
"""
import cv2
import numpy as np

_CASCADE = None


def _get_cascade():
    global _CASCADE
    if _CASCADE is None:
        path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _CASCADE = cv2.CascadeClassifier(path)
    return _CASCADE


def count_faces(image_bytes):
    """Number of faces detected in raw image bytes, or None if undecodable."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = _get_cascade().detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
    )
    return len(faces)


def face_visible(image_bytes):
    """True when at least one face is visible in the image bytes."""
    count = count_faces(image_bytes)
    return bool(count)


def validate_selfie_face(selfie_file):
    """Check an uploaded selfie file. Returns (ok, reason)."""
    try:
        image_bytes = selfie_file.read()
    except Exception:
        return False, "selfie could not be read"
    finally:
        try:
            selfie_file.seek(0)
        except Exception:
            pass
    count = count_faces(image_bytes)
    if count is None:
        return False, "selfie could not be read"
    if count == 0:
        return False, "no face visible in the selfie"
    return True, None
