
import ipaddress
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator

from rest_framework import serializers


def validate_destination_url(value):
    """
    Validate a destination URL before creating or updating a short link.

    Only public HTTP and HTTPS destinations are accepted.
    Local, private, reserved, malformed and self-referencing destinations
    are rejected.
    """
    if not isinstance(value, str) or not value:
        raise serializers.ValidationError("A URL is required.")

    if value != value.strip() or any(ord(char) < 32 for char in value):
        raise serializers.ValidationError("URL contains invalid whitespace.")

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

        if any(not label_pattern.fullmatch(label) for label in labels):
            raise serializers.ValidationError("Hostname is invalid.")

    else:
        if not ip.is_global:
            raise serializers.ValidationError(
                "Private or reserved IP addresses are not allowed."
            )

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
