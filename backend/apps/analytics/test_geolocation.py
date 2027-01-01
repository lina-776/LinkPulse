from unittest import TestCase
from unittest.mock import patch

from apps.analytics.geolocation import get_country


class GeolocationTests(TestCase):
    def test_private_address_is_unknown(self):
        self.assertEqual(get_country("127.0.0.1"), "Unknown")

    @patch("apps.analytics.geolocation.urlopen", side_effect=TimeoutError)
    def test_timeout_is_unknown(self, fake_urlopen):
        self.assertEqual(get_country("8.8.8.8"), "Unknown")
