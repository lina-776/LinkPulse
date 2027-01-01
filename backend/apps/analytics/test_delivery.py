import io
import os
from unittest import TestCase
from unittest.mock import patch

from django.test import RequestFactory

from apps.analytics.client_ip import get_client_ip
from apps.analytics.geolocation import get_country
from apps.analytics.publisher import send_click_to_queue


class DeliveryTests(TestCase):
    @patch("apps.analytics.geolocation.urlopen")
    def test_successful_geolocation(self, fake_urlopen):
        fake_urlopen.return_value = io.BytesIO(
            b'{"success": true, "country": "Algeria"}'
        )
        self.assertEqual(get_country("8.8.8.8"), "Algeria")

    @patch.dict(
        os.environ,
        {
            "QSTASH_TOKEN": "fake",
            "QSTASH_URL": "https://example.com",
            "QSTASH_WORKER_URL": "https://example.com/worker",
        },
    )
    @patch("apps.analytics.publisher.urlopen", side_effect=TimeoutError)
    def test_publisher_failure_does_not_raise(self, fake_urlopen):
        with self.assertLogs("apps.analytics.publisher", level="WARNING"):
            send_click_to_queue(1, "8.8.8.8")
        fake_urlopen.assert_called_once()

    @patch.dict(os.environ, {"TRUSTED_PROXY_COUNT": "0"})
    def test_forged_ip_header_is_ignored(self):
        request = RequestFactory().get(
            "/", HTTP_X_FORWARDED_FOR="1.2.3.4", REMOTE_ADDR="8.8.8.8"
        )
        self.assertEqual(get_client_ip(request), "8.8.8.8")
