import json
from django.test import TestCase
from django.urls import reverse

from .models import UserEvent, UserFeedback


class AnalyticsTests(TestCase):
    def test_record_event_and_summary(self):
        payload = {
            "session_id": "sess_test_1",
            "event_type": "page_stay",
            "page_path": "/spots/1/",
            "page_title": "太平老街",
            "target": "頁面前景停留",
            "duration_ms": 12500,
        }
        r = self.client.post(
            reverse("analytics:record_event"),
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        self.assertEqual(UserEvent.objects.count(), 1)

        s = self.client.get(reverse("analytics:events_summary"))
        self.assertEqual(s.status_code, 200)
        data = s.json()
        self.assertEqual(data["total_events"], 1)
        self.assertEqual(data["page_dwell"][0]["avg_seconds"], 12.5)

    def test_submit_feedback(self):
        payload = {
            "session_id": "sess_test_2",
            "page_path": "/",
            "rating": "like",
            "nickname": "第 2 組 王同學",
            "comment": "查詢入口放在第一屏很直覺！",
        }
        r = self.client.post(
            reverse("analytics:submit_feedback"),
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["likes"], 1)
        self.assertEqual(UserFeedback.objects.count(), 1)
        self.assertEqual(UserEvent.objects.filter(event_type="feedback_comment").count(), 1)

    def test_dashboard_and_csv_exports(self):
        self.assertEqual(self.client.get(reverse("analytics:dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("analytics:export_events_csv")).status_code, 200)
        self.assertEqual(self.client.get(reverse("analytics:export_feedback_csv")).status_code, 200)
