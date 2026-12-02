"""View tests for marking attendance end to end."""
import base64
from datetime import time
from unittest.mock import patch

import cv2
import numpy as np
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.utils import timezone

from attendance.models import AttendanceAttempt, AttendanceRecord
from attendance.services import is_early_leave, is_late


def blank_selfie_data_url():
    blank = np.zeros((200, 200, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", blank)
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()


@override_settings(COMPANY_NETWORKS=["127.0.0.1/32"])
class MarkAttendanceViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("emp", password="StrongPass123!")
        self.client.login(username="emp", password="StrongPass123!")
        self.post_data = {
            "action": "check_in",
            "latitude": "31.5204",
            "longitude": "74.3587",
            "selfie": blank_selfie_data_url(),
        }

    def post_mark(self, **overrides):
        data = dict(self.post_data)
        data.update(overrides)
        return self.client.post("/attendance/mark/", data, REMOTE_ADDR="127.0.0.1")

    def test_mark_page_requires_login(self):
        self.client.logout()
        response = self.client.get("/attendance/mark/")
        self.assertEqual(response.status_code, 302)

    def test_mark_page_loads(self):
        self.assertEqual(self.client.get("/attendance/mark/").status_code, 200)

    @patch("attendance.views.validate_selfie_face", return_value=(True, None))
    def test_check_in_success(self, _mock_face):
        response = self.post_mark()
        self.assertEqual(response.status_code, 302)
        record = AttendanceRecord.objects.get(employee=self.user)
        self.assertIsNotNone(record.check_in)
        self.assertEqual(record.is_late, is_late(record.check_in))
        attempt = AttendanceAttempt.objects.get(employee=self.user)
        self.assertTrue(attempt.success)

    def test_check_in_denied_off_wifi(self):
        response = self.client.post(
            "/attendance/mark/", self.post_data, REMOTE_ADDR="8.8.8.8"
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(AttendanceRecord.objects.filter(employee=self.user).exists())
        attempt = AttendanceAttempt.objects.get(employee=self.user)
        self.assertFalse(attempt.success)
        self.assertEqual(attempt.reason, "not on company WiFi")

    @patch("attendance.views.validate_selfie_face", return_value=(True, None))
    def test_check_in_denied_outside_geofence(self, _mock_face):
        self.post_mark(latitude="31.5500", longitude="74.4000")
        attempt = AttendanceAttempt.objects.get(employee=self.user)
        self.assertFalse(attempt.success)
        self.assertEqual(attempt.reason, "outside the office location")

    def test_check_in_denied_when_no_face_in_selfie(self):
        response = self.post_mark()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no face visible")
        self.assertFalse(AttendanceRecord.objects.filter(employee=self.user).exists())

    @patch("attendance.views.validate_selfie_face", return_value=(True, None))
    def test_duplicate_check_in_rejected(self, _mock_face):
        self.post_mark()
        self.post_mark()
        self.assertEqual(AttendanceRecord.objects.filter(employee=self.user).count(), 1)
        denied = AttendanceAttempt.objects.filter(success=False).count()
        self.assertEqual(denied, 1)

    @patch("attendance.views.validate_selfie_face", return_value=(True, None))
    def test_check_out_needs_check_in_first(self, _mock_face):
        self.post_mark(action="check_out")
        self.assertFalse(AttendanceRecord.objects.filter(employee=self.user).exists())
        attempt = AttendanceAttempt.objects.get(employee=self.user)
        self.assertIn("check in", attempt.reason)

    @patch("attendance.views.validate_selfie_face", return_value=(True, None))
    def test_check_out_after_check_in(self, _mock_face):
        self.post_mark()
        response = self.post_mark(action="check_out")
        self.assertEqual(response.status_code, 302)
        record = AttendanceRecord.objects.get(employee=self.user)
        self.assertIsNotNone(record.check_out)
        self.assertIsNotNone(record.working_hours)

    @patch("attendance.views.validate_selfie_face", return_value=(True, None))
    def test_duplicate_check_out_rejected(self, _mock_face):
        self.post_mark()
        self.post_mark(action="check_out")
        self.post_mark(action="check_out")
        record = AttendanceRecord.objects.get(employee=self.user)
        self.assertIsNotNone(record.check_out)
        self.assertEqual(AttendanceAttempt.objects.filter(success=False).count(), 1)

    def test_late_and_early_leave_rules(self):
        today = timezone.localdate()
        late_dt = timezone.make_aware(timezone.datetime.combine(today, time(9, 30)))
        on_time = timezone.make_aware(timezone.datetime.combine(today, time(9, 5)))
        self.assertTrue(is_late(late_dt))
        self.assertFalse(is_late(on_time))
        early = timezone.make_aware(timezone.datetime.combine(today, time(17, 0)))
        on_time_out = timezone.make_aware(timezone.datetime.combine(today, time(18, 30)))
        self.assertTrue(is_early_leave(early))
        self.assertFalse(is_early_leave(on_time_out))
