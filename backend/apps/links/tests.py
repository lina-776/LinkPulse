
import json
import string
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.links.models import Link
from apps.analytics.models import Click


class LinkTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="owner",
            password="ownerpass123",
        )

        self.other_user = User.objects.create_user(
            username="other",
            password="otherpass123",
        )

        self.access_token = str(
            RefreshToken.for_user(self.user).access_token
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {self.access_token}"
        )

    def test_create_link_without_auth(self):
        self.client.credentials()

        response = self.client.post(
            "/api/links/",
            {
                "original_url": "https://example.com",
                "short_code": "abc123",
            },
            format="json",
        )

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_create_link_with_auth(self):
        response = self.client.post(
            "/api/links/",
            {
                "original_url": "https://example.com/python",
                "short_code": "pycourse",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            Link.objects.filter(
                short_code="pycourse",
                user=self.user,
            ).exists()
        )

    def test_duplicate_short_code_rejected(self):
        Link.objects.create(
            user=self.user,
            original_url="https://example.com/one",
            short_code="duplicate",
        )

        response = self.client.post(
            "/api/links/",
            {
                "original_url": "https://example.com/two",
                "short_code": "duplicate",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_user_cannot_see_other_users_link(self):
        Link.objects.create(
            user=self.other_user,
            original_url="https://example.com/other",
            short_code="otherlink",
        )

        response = self.client.get("/api/links/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data["results"]), 0)

    def test_redirect_records_click(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/target",
            short_code="clickme",
        )

        response = self.client.get("/clickme/")

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            1,
        )

    def test_expired_link_returns_410(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/expired",
            short_code="expired1",
            expires_at=timezone.now() - timedelta(days=1),
        )

        response = self.client.get("/expired1/")

        self.assertEqual(response.status_code, 410)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            0,
        )

    def test_disabled_link_returns_404(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/disabled",
            short_code="disabled1",
            is_active=False,
        )

        response = self.client.get("/disabled1/")

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            0,
        )


class LinkUpdateTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="updateuser",
            password="password123",
        )

        self.other_user = User.objects.create_user(
            username="otheruser2",
            password="password123",
        )

        self.access_token = str(
            RefreshToken.for_user(self.user).access_token
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {self.access_token}"
        )

    def test_update_link_with_existing_alias(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/1",
            short_code="myalias",
        )

        response = self.client.patch(
            f"/api/links/{link.id}/",
            {"short_code": "myalias"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_update_link_with_other_users_alias(self):
        Link.objects.create(
            user=self.other_user,
            original_url="https://example.com/2",
            short_code="otheralias",
        )

        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/3",
            short_code="myalias",
        )

        response = self.client.patch(
            f"/api/links/{link.id}/",
            {"short_code": "otheralias"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )


class Base62GenerationTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="base62user",
            password="password123",
        )

    def test_generated_code_has_six_characters(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com",
        )

        self.assertEqual(len(link.short_code), 6)

    def test_generated_code_uses_only_base62_characters(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com",
        )

        allowed = set(string.ascii_letters + string.digits)

        self.assertTrue(set(link.short_code).issubset(allowed))

    def test_generated_codes_are_unique(self):
        first = Link.objects.create(
            user=self.user,
            original_url="https://example.com/first",
        )

        second = Link.objects.create(
            user=self.user,
            original_url="https://example.com/second",
        )

        self.assertNotEqual(first.short_code, second.short_code)

    def test_generator_retries_when_code_already_exists(self):
        Link.objects.create(
            user=self.user,
            original_url="https://example.com/first",
            short_code="taken1",
        )

        with patch(
            "apps.links.models.generate_short_code",
            side_effect=["taken1", "fresh1"],
        ):
            link = Link.objects.create(
                user=self.user,
                original_url="https://example.com/second",
            )

        self.assertEqual(link.short_code, "fresh1")


class LinkURLValidationTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="urltestuser",
            password="password123",
        )

        token = str(
            RefreshToken.for_user(self.user).access_token
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def create_link(self, url):
        return self.client.post(
            "/api/links/",
            {"original_url": url},
            format="json",
        )

    def test_valid_https_url_is_accepted(self):
        response = self.create_link("https://example.com/page")

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_valid_http_url_is_accepted(self):
        response = self.create_link("http://example.org")

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_javascript_url_is_rejected(self):
        response = self.create_link("javascript:alert(1)")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_ftp_url_is_rejected(self):
        response = self.create_link("ftp://example.com/file")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_localhost_is_rejected(self):
        response = self.create_link("http://localhost:8000")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_private_ipv4_is_rejected(self):
        response = self.create_link("http://192.168.1.1")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_loopback_ipv4_is_rejected(self):
        response = self.create_link("http://127.0.0.1")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_loopback_ipv6_is_rejected(self):
        response = self.create_link("http://[::1]")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_url_without_hostname_is_rejected(self):
        response = self.create_link("https:///page")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_url_with_credentials_is_rejected(self):
        response = self.create_link(
            "https://username:password@example.com"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_linkpulse_domain_is_rejected(self):
        with override_settings(
            LINKPULSE_PUBLIC_DOMAINS=["linkpulse.example.com"]
        ):
            response = self.create_link(
                "https://linkpulse.example.com/dashboard"
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )


class LinkClickLimitTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="clicklimituser",
            password="password123",
        )

        token = str(
            RefreshToken.for_user(self.user).access_token
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def test_link_allows_only_maximum_number_of_clicks(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/limited",
            short_code="limited1",
            max_clicks=2,
        )

        first_response = self.client.get("/limited1/")
        second_response = self.client.get("/limited1/")
        third_response = self.client.get("/limited1/")

        self.assertEqual(first_response.status_code, 302)
        self.assertEqual(second_response.status_code, 302)
        self.assertEqual(third_response.status_code, 410)

        link.refresh_from_db()

        self.assertEqual(link.click_count, 2)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            2,
        )

    def test_link_without_maximum_allows_multiple_clicks(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/unlimited",
            short_code="unlimit1",
        )

        for _ in range(3):
            response = self.client.get("/unlimit1/")
            self.assertEqual(response.status_code, 302)

        link.refresh_from_db()

        self.assertEqual(link.click_count, 3)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            3,
        )

    def test_zero_max_clicks_is_rejected(self):
        response = self.client.post(
            "/api/links/",
            {
                "original_url": "https://example.com/zero-limit",
                "max_clicks": 0,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_exhausted_link_does_not_record_an_extra_click(self):
        link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/exhausted",
            short_code="exhaust1",
            max_clicks=1,
            click_count=1,
        )

        response = self.client.get("/exhaust1/")

        self.assertEqual(response.status_code, 410)

        link.refresh_from_db()

        self.assertEqual(link.click_count, 1)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            0,
        )


class HealthAndDocumentationTests(APITestCase):

    def test_health_endpoint_returns_database_status(self):
        response = self.client.get("/api/health/")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["service"],
            "LinkPulse API",
        )

        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["database"], "connected")

    def test_api_root_returns_linkpulse_information(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["service"],
            "LinkPulse API",
        )

    def test_openapi_schema_is_available(self):
        response = self.client.get(
            "/api/schema/",
            HTTP_ACCEPT="application/vnd.oai.openapi+json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "application/vnd.oai.openapi+json",
            response["Content-Type"],
        )

        schema = json.loads(response.content.decode("utf-8"))

        self.assertIn("openapi", schema)

        self.assertEqual(
            schema["info"]["title"],
            "LinkPulse API",
        )

    def test_swagger_documentation_is_available(self):
        response = self.client.get("/api/docs/")

        self.assertEqual(response.status_code, 200)

    def test_redoc_documentation_is_available(self):
        response = self.client.get("/api/redoc/")

        self.assertEqual(response.status_code, 200)


class RedirectSecurityTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="redirectsecurity",
            password="password123",
        )

        self.link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/secure",
            short_code="secure1",
        )

    def test_post_request_cannot_trigger_redirect(self):
        response = self.client.post("/secure1/")

        self.assertEqual(response.status_code, 405)

        self.link.refresh_from_db()

        self.assertEqual(self.link.click_count, 0)

        self.assertEqual(
            Click.objects.filter(link=self.link).count(),
            0,
        )

    def test_head_request_cannot_trigger_redirect(self):
        response = self.client.head("/secure1/")

        self.assertEqual(response.status_code, 405)

        self.link.refresh_from_db()

        self.assertEqual(self.link.click_count, 0)

    def test_redirect_response_is_not_cached(self):
        response = self.client.get("/secure1/")

        self.assertEqual(response.status_code, 302)

        cache_control = response.headers.get("Cache-Control", "")

        self.assertIn("no-store", cache_control)
        self.assertIn("no-cache", cache_control)

    def test_malformed_referrer_does_not_break_redirect(self):
        response = self.client.get(
            "/secure1/",
            HTTP_REFERER="not-a-valid-url",
        )

        self.assertEqual(response.status_code, 302)

        click = Click.objects.get(link=self.link)

        self.assertIsNone(click.referrer)

    def test_oversized_referrer_is_ignored(self):
        oversized_referrer = (
            "https://example.com/" + ("a" * 2100)
        )

        response = self.client.get(
            "/secure1/",
            HTTP_REFERER=oversized_referrer,
        )

        self.assertEqual(response.status_code, 302)

        click = Click.objects.get(link=self.link)

        self.assertIsNone(click.referrer)

    def test_valid_referrer_is_recorded(self):
        valid_referrer = "https://google.com/search"

        response = self.client.get(
            "/secure1/",
            HTTP_REFERER=valid_referrer,
        )

        self.assertEqual(response.status_code, 302)

        click = Click.objects.get(link=self.link)

        self.assertEqual(click.referrer, valid_referrer)

    def test_invalid_user_agent_does_not_break_redirect(self):
        response = self.client.get(
            "/secure1/",
            HTTP_USER_AGENT="",
        )

        self.assertEqual(response.status_code, 302)

        click = Click.objects.get(link=self.link)

        self.assertEqual(click.user_agent, "")
        self.assertEqual(click.browser, "Unknown")


class RedirectThrottleTests(APITestCase):

    def setUp(self):
        cache.clear()

        self.user = User.objects.create_user(
            username="throttleowner",
            password="test-password-123",
        )

        self.link = Link.objects.create(
            user=self.user,
            original_url="https://example.com/throttle-test",
            short_code="throttle1",
        )

    @patch(
        "apps.links.throttles.RedirectAnonRateThrottle.THROTTLE_RATES",
        {"redirect": "2/min"},
    )
    def test_anonymous_redirect_requests_are_rate_limited(self):
        first_response = self.client.get("/throttle1/")
        second_response = self.client.get("/throttle1/")
        third_response = self.client.get("/throttle1/")

        self.assertEqual(first_response.status_code, 302)
        self.assertEqual(second_response.status_code, 302)
        self.assertEqual(third_response.status_code, 429)

        self.assertIn("Retry-After", third_response.headers)

        self.link.refresh_from_db()

        self.assertEqual(self.link.click_count, 2)

        self.assertEqual(
            Click.objects.filter(link=self.link).count(),
            2,
        )
