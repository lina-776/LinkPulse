
import ipaddress
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import serializers

from apps.links.models import Link


class LinkSerializer(serializers.ModelSerializer):
    click_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Link
        fields = [
            "id",
            "original_url",
            "short_code",
            "is_active",
            "expires_at",
            "max_clicks",
            "click_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "click_count",
            "created_at",
            "updated_at",
        ]

    def validate_short_code(self, value):
        if value and not value.isalnum():
            raise serializers.ValidationError(
                "Short code can only contain letters and numbers."
            )

        if value:
            queryset = Link.objects.filter(short_code=value)

            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError(
                    "This short code is already taken."
                )

        return value

    def validate_max_clicks(self, value):
        if value is not None and value < 1:
            raise serializers.ValidationError(
                "Maximum clicks must be at least 1, or null for unlimited clicks."
            )

        return value

    def validate_original_url(self, value):
        if not isinstance(value, str) or not value:
            raise serializers.ValidationError("A URL is required.")

        if value != value.strip() or any(
            ord(char) < 32 for char in value
        ):
            raise serializers.ValidationError(
                "URL contains invalid whitespace."
            )

        try:
            parsed = urlsplit(value)
            parsed.port
            hostname = parsed.hostname

        except ValueError:
            raise serializers.ValidationError("URL is malformed.")

        if parsed.scheme.lower() not in ("http", "https"):
            raise serializers.ValidationError(
                "Only HTTP and HTTPS URLs are allowed."
            )

        if not parsed.netloc or not hostname:
            raise serializers.ValidationError(
                "URL must include a valid hostname."
            )

        if parsed.username is not None or parsed.password is not None:
            raise serializers.ValidationError(
                "URLs containing usernames or passwords are not allowed."
            )

        try:
            URLValidator(schemes=["http", "https"])(value)
        except DjangoValidationError:
            raise serializers.ValidationError(
                "Enter a valid HTTP or HTTPS URL."
            )

        hostname = hostname.rstrip(".").lower()

        blocked_suffixes = (
            ".localhost",
            ".local",
            ".internal",
            ".lan",
            ".home",
            ".test",
            ".invalid",
        )

        if (
            hostname == "localhost"
            or any(hostname.endswith(suffix) for suffix in blocked_suffixes)
        ):
            raise serializers.ValidationError(
                "Local and internal hostnames are not allowed."
            )

        try:
            ip = ipaddress.ip_address(hostname)

            if not ip.is_global:
                raise serializers.ValidationError(
                    "Private or reserved IP addresses are not allowed."
                )

        except ValueError:
            try:
                ascii_hostname = hostname.encode("idna").decode("ascii")
            except UnicodeError:
                raise serializers.ValidationError("Hostname is invalid.")

            if len(ascii_hostname) > 253:
                raise serializers.ValidationError("Hostname is too long.")

            labels = ascii_hostname.split(".")

            if len(labels) < 2:
                raise serializers.ValidationError(
                    "URL must use a valid public domain."
                )

            label_pattern = re.compile(
                r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$"
            )

            if any(
                not label_pattern.fullmatch(label)
                for label in labels
            ):
                raise serializers.ValidationError("Hostname is invalid.")

        configured_domains = getattr(
            settings,
            "LINKPULSE_PUBLIC_DOMAINS",
            [],
        )

        normalized_domains = {
            domain.strip().lower().rstrip(".")
            for domain in configured_domains
            if domain.strip()
        }

        if hostname in normalized_domains:
            raise serializers.ValidationError(
                "You cannot shorten a URL pointing back to LinkPulse."
            )

        return value

    def validate(self, attrs):
        original_url = attrs.get("original_url")

        if original_url:
            request = self.context.get("request")
            user = getattr(request, "user", None)

            if user and user.is_authenticated:
                existing = Link.objects.filter(
                    user=user,
                    original_url=original_url,
                )

                if self.instance:
                    existing = existing.exclude(pk=self.instance.pk)

                if existing.exists():
                    raise serializers.ValidationError({
                        "original_url": (
                            "You already have a link for this URL. "
                            "To create a new alias, delete the existing "
                            "link first or use a different URL."
                        )
                    })

        return attrs
