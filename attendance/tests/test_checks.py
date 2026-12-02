"""Tests for the WiFi gate, the geofence and the face check."""
from unittest.mock import patch

import cv2
import numpy as np
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from attendance.checks import validate_location, validate_wifi
from attendance.face import count_faces, face_visible
from attendance.utils import distance_from_office, is_company_wifi, is_inside_geofence


def blank_jpeg_bytes():
    blank = np.zeros((200, 200, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", blank)
    return buf.tobytes()


class WifiCheckTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @override_settings(COMPANY_NETWORKS=["192.168.1.0/24"])
    def test_ip_inside_company_network_allowed(self):
        request = self.factory.get("/", REMOTE_ADDR="192.168.1.50")
        self.assertTrue(is_company_wifi(request))
        self.assertEqual(validate_wifi(request), (True, None))

    @override_settings(COMPANY_NETWORKS=["192.168.1.0/24"])
    def test_ip_outside_company_network_denied(self):
        request = self.factory.get("/", REMOTE_ADDR="10.0.0.5")
        self.assertFalse(is_company_wifi(request))
        self.assertEqual(validate_wifi(request), (False, "not on company WiFi"))

    @override_settings(COMPANY_NETWORKS=["192.168.1.0/24", "10.10.0.0/16"])
    def test_second_network_allowed(self):
        request = self.factory.get("/", REMOTE_ADDR="10.10.3.9")
        self.assertTrue(is_company_wifi(request))

    @override_settings(COMPANY_NETWORKS=["192.168.1.0/24"])
    def test_forwarded_for_header_used(self):
        request = self.factory.get(
            "/", REMOTE_ADDR="8.8.8.8", HTTP_X_FORWARDED_FOR="192.168.1.7"
        )
        self.assertTrue(is_company_wifi(request))

    def test_bad_ip_denied(self):
        request = self.factory.get("/", REMOTE_ADDR="not-an-ip")
        self.assertFalse(is_company_wifi(request))


class GeofenceTests(SimpleTestCase):
    def test_office_point_is_inside(self):
        self.assertTrue(is_inside_geofence(31.5204, 74.3587))
        self.assertAlmostEqual(distance_from_office(31.5204, 74.3587), 0, places=1)

    def test_near_point_is_inside(self):
        # About 100 metres north of the office.
        self.assertTrue(is_inside_geofence(31.5213, 74.3587))

    def test_far_point_is_outside(self):
        self.assertFalse(is_inside_geofence(31.5500, 74.4000))
        self.assertGreater(distance_from_office(31.5500, 74.4000), 5000)

    def test_validate_location_rejects_missing_and_bad_values(self):
        self.assertEqual(validate_location(None, None), (False, "location not provided"))
        self.assertEqual(validate_location(999, 999), (False, "location not valid"))
        self.assertEqual(validate_location(31.55, 74.40), (False, "outside the office location"))

    def test_validate_location_accepts_office(self):
        self.assertEqual(validate_location(31.5204, 74.3587), (True, None))


class FaceCheckTests(SimpleTestCase):
    def test_blank_image_has_no_face(self):
        self.assertEqual(count_faces(blank_jpeg_bytes()), 0)
        self.assertFalse(face_visible(blank_jpeg_bytes()))

    def test_garbage_bytes_return_none(self):
        self.assertIsNone(count_faces(b"not an image"))

    @patch("attendance.face.count_faces", return_value=1)
    def test_mocked_detector_positive_path(self, _mock):
        self.assertTrue(face_visible(b"fake-bytes"))
