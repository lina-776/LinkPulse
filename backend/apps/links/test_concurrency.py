
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection
from django.test import TransactionTestCase, override_settings

from rest_framework.test import APIClient

from apps.links.models import Link
from apps.analytics.models import Click


User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class LinkRedirectConcurrencyTests(TransactionTestCase):
    """
    Verify that concurrent PostgreSQL redirects cannot exceed
    a link's maximum click allowance.
    """

    def test_concurrent_redirects_respect_max_clicks(self):

        # This test specifically verifies PostgreSQL concurrency.
        if connection.vendor != "postgresql":
            self.skipTest("This test requires PostgreSQL.")

        user = User.objects.create_user(
            username="concurrency_owner",
            password="TestPassword123!",
        )

        link = Link.objects.create(
            user=user,
            original_url="https://example.com/concurrency",
            short_code="concur01",
            max_clicks=3,
        )

        short_code = link.short_code

        request_count = 10
        max_clicks = 3

        # Make all requests start as close together as possible.
        barrier = Barrier(request_count)

        def send_redirect(_):
            close_old_connections()

            try:
                client = APIClient()

                barrier.wait(timeout=15)

                response = client.get(
                    f"/{short_code}/",
                    follow=False,
                )

                return response.status_code

            finally:
                close_old_connections()

        # Bypass the anonymous throttle so this test measures
        # database concurrency, not rate limiting.
        with patch(
            "apps.links.views.RedirectAnonRateThrottle.allow_request",
            return_value=True,
        ):
            with ThreadPoolExecutor(
                max_workers=request_count
            ) as executor:
                statuses = list(
                    executor.map(send_redirect, range(request_count))
                )

        # Refresh the database values after all requests finish.
        link.refresh_from_db()

        successful_redirects = statuses.count(302)
        rejected_redirects = statuses.count(410)

        # Exactly three requests should succeed.
        self.assertEqual(successful_redirects, max_clicks)

        # The remaining seven requests should be rejected.
        self.assertEqual(
            rejected_redirects,
            request_count - max_clicks,
        )

        # The click counter must never exceed the quota.
        self.assertEqual(link.click_count, max_clicks)

        # Exactly three click records should exist.
        self.assertEqual(
            Click.objects.filter(link_id=link.pk).count(),
            max_clicks,
        )
