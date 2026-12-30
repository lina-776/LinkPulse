from unittest.mock import patch
from datetime import timedelta

from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from rest_framework.exceptions import ValidationError

from apps.links.models import Link, generate_short_code
from apps.links.serializers import LinkSerializer


class Base62BusinessLogicTests(SimpleTestCase):
    """Tests for Base62 short-code generation."""

    def test_generated_code_has_six_base62_characters(self):
        code = generate_short_code()

        self.assertEqual(len(code), 6)
        self.assertRegex(code, r"^[a-zA-Z0-9]{6}$")

    def test_generated_codes_differ_for_distinct_character_draws(self):
        # Deterministically simulate two different random draws.
        with patch(
            "apps.links.services.short_code.secrets.choice",
            side_effect=list("abcdefghijkl"),
        ):
            first_code = generate_short_code()
            second_code = generate_short_code()

        self.assertEqual(first_code, "abcdef")
        self.assertEqual(second_code, "ghijkl")
        self.assertNotEqual(first_code, second_code)


class CustomAliasBusinessLogicTests(SimpleTestCase):
    """Tests for custom short-code validation."""

    def setUp(self):
        self.serializer = LinkSerializer()

    def test_invalid_alias_characters_are_rejected(self):
        invalid_aliases = [
            "my-alias",
            "my_alias",
            "my alias",
            "alias!",
        ]

        for alias in invalid_aliases:
            with self.subTest(alias=alias):
                with self.assertRaises(ValidationError):
                    self.serializer.validate_short_code(alias)

    def test_available_alias_is_accepted(self):
        with patch(
            "apps.links.serializers.Link.objects.filter"
        ) as mock_filter:
            mock_filter.return_value.exists.return_value = False

            result = self.serializer.validate_short_code("Custom123")

        self.assertEqual(result, "Custom123")

    def test_duplicate_alias_is_rejected(self):
        with patch(
            "apps.links.serializers.Link.objects.filter"
        ) as mock_filter:
            mock_filter.return_value.exists.return_value = True

            with self.assertRaises(ValidationError):
                self.serializer.validate_short_code("Taken123")


class DestinationURLBusinessLogicTests(SimpleTestCase):
    """Tests for destination URL security rules."""

    def setUp(self):
        self.serializer = LinkSerializer()

    def test_valid_public_http_and_https_urls_are_accepted(self):
        urls = [
            "http://example.com",
            "https://example.com/page",
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(
                    self.serializer.validate_original_url(url),
                    url,
                )

    def test_non_http_schemes_are_rejected(self):
        invalid_urls = [
            "javascript:alert(1)",
            "ftp://example.com/file",
            "file:///etc/passwd",
        ]

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValidationError):
                    self.serializer.validate_original_url(url)

    def test_private_and_local_destinations_are_rejected(self):
        invalid_urls = [
            "http://localhost:8000",
            "http://127.0.0.1",
            "http://192.168.1.1",
            "http://[::1]",
            "http://server.internal",
        ]

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValidationError):
                    self.serializer.validate_original_url(url)

    @override_settings(
        LINKPULSE_PUBLIC_DOMAINS=["linkpulse.example.com"]
    )
    def test_linkpulse_own_domain_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.serializer.validate_original_url(
                "https://linkpulse.example.com/dashboard"
            )


class LinkExpirationBusinessLogicTests(SimpleTestCase):
    """Tests for link expiration eligibility."""

    def test_link_without_expiration_never_expires(self):
        link = Link(expires_at=None)

        self.assertFalse(link.is_expired())

    def test_link_with_future_expiration_is_not_expired(self):
        link = Link(
            expires_at=timezone.now() + timedelta(days=1)
        )

        self.assertFalse(link.is_expired())

    def test_link_at_expiration_boundary_is_expired(self):
        fixed_time = timezone.now()

        link = Link(expires_at=fixed_time)

        with patch(
            "apps.links.models.timezone.now",
            return_value=fixed_time,
        ):
            self.assertTrue(link.is_expired())


class ClickQuotaBusinessLogicTests(SimpleTestCase):
    """Tests for maximum-click eligibility."""

    def test_unlimited_link_is_never_exhausted(self):
        link = Link(
            max_clicks=None,
            click_count=1000,
        )

        self.assertFalse(link.is_exhausted())

    def test_link_below_click_limit_is_not_exhausted(self):
        link = Link(
            max_clicks=5,
            click_count=4,
        )

        self.assertFalse(link.is_exhausted())

    def test_link_at_click_limit_is_exhausted(self):
        link = Link(
            max_clicks=5,
            click_count=5,
        )

        self.assertTrue(link.is_exhausted())

    def test_link_above_click_limit_is_exhausted(self):
        link = Link(
            max_clicks=5,
            click_count=6,
        )

        self.assertTrue(link.is_exhausted())