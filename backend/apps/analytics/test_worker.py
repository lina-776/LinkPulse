import os
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase

from apps.analytics.models import Click
from apps.links.models import Link

URL = "/api/analytics/worker/click-country/"
FAKE_KEYS = {
    "QSTASH_CURRENT_SIGNING_KEY": "fake-current",
    "QSTASH_NEXT_SIGNING_KEY": "fake-next",
}


@patch.dict(os.environ, FAKE_KEYS)
class ClickCountryWorkerTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username="worker", password="testpass123")
        link = Link.objects.create(user=user, original_url="https://example.com")
        self.click = Click.objects.create(link=link)

    def send(self):
        return self.client.post(
            URL,
            data={"click_id": self.click.pk, "ip": "8.8.8.8"},
            content_type="application/json",
        )

    def test_unsigned_message_is_rejected(self):
        self.assertEqual(self.send().status_code, 401)

    @patch("apps.analytics.worker.get_country", side_effect=["Algeria", "France"])
    @patch("apps.analytics.worker.Receiver")
    def test_retry_does_not_duplicate_or_overwrite(self, receiver, lookup):
        self.assertEqual(self.send().status_code, 200)
        self.assertEqual(self.send().status_code, 200)

        self.click.refresh_from_db()
        self.assertEqual(self.click.country, "Algeria")
        self.assertEqual(Click.objects.count(), 1)
