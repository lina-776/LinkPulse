
from dataclasses import dataclass
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.analytics.models import Click
from apps.analytics.utils import parse_user_agent
from apps.links.models import Link


@dataclass(frozen=True)
class RedirectResult:
    """Represent the outcome of a short-link redirect attempt."""

    destination_url: str | None = None
    status_code: int | None = None
    message: str | None = None


def get_safe_referrer(referrer):
    """Return a valid HTTP(S) referrer or None."""

    if not isinstance(referrer, str):
        return None

    referrer = referrer.strip()

    if not referrer or len(referrer) > 2048:
        return None

    if any(ord(char) < 32 or ord(char) == 127 for char in referrer):
        return None

    try:
        parsed = urlsplit(referrer)

        # Validate the port as well as the URL structure.
        parsed.port

        if parsed.scheme.lower() not in ("http", "https"):
            return None

        if not parsed.netloc or not parsed.hostname:
            return None

        if parsed.username is not None or parsed.password is not None:
            return None

        URLValidator(schemes=["http", "https"])(referrer)

    except (ValueError, DjangoValidationError):
        return None

    return referrer


def process_redirect(link, *, user_agent, referrer):
    """
    Enforce redirect eligibility and record an accepted click atomically.

    Returns a RedirectResult describing either the destination or
    the reason the redirect was rejected.
    """

    parsed = parse_user_agent(user_agent)
    now = timezone.now()

    with transaction.atomic():

        # Check eligibility and increment the counter atomically.
        updated = (
            Link.objects.filter(
                pk=link.pk,
                is_active=True,
            )
            .filter(
                Q(expires_at__isnull=True)
                | Q(expires_at__gt=now)
            )
            .filter(
                Q(max_clicks__isnull=True)
                | Q(click_count__lt=F("max_clicks"))
            )
            .update(
                click_count=F("click_count") + 1
            )
        )

        if updated == 0:
            try:
                link.refresh_from_db(
                    fields=[
                        "is_active",
                        "expires_at",
                        "max_clicks",
                        "click_count",
                    ]
                )

            except Link.DoesNotExist:
                return RedirectResult(
                    status_code=404,
                    message="Short link not found.",
                )

            if not link.is_active:
                return RedirectResult(
                    status_code=404,
                    message="This link is inactive.",
                )

            if link.is_expired():
                return RedirectResult(
                    status_code=410,
                    message="This link has expired.",
                )

            if link.is_exhausted():
                return RedirectResult(
                    status_code=410,
                    message=(
                        "This link has reached its maximum number of clicks."
                    ),
                )

            return RedirectResult(
                status_code=410,
                message="This link is currently unavailable.",
            )

        # Refresh the destination and create the click record
        # inside the same database transaction.
        link.refresh_from_db(fields=["original_url"])

        Click.objects.create(
            link=link,
            referrer=referrer,
            user_agent=user_agent,
            browser=parsed["browser"],
            device_category=parsed["device_category"],
            operating_system=parsed["operating_system"],
        )

    return RedirectResult(
        destination_url=link.original_url,
    )
