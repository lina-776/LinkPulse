from math import ceil

from apps.links.throttles import (
    RedirectAnonRateThrottle,
    RedirectThrottleScope,
)

from urllib.parse import urlsplit

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import F, Q
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.links.models import Link
from apps.links.serializers import LinkSerializer
from apps.analytics.models import Click
from apps.analytics.utils import parse_user_agent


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


class LinkListCreateView(generics.ListCreateAPIView):
    serializer_class = LinkSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Link.objects.filter(user=user)

        # Search
        search = self.request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(short_code__icontains=search)
                | Q(original_url__icontains=search)
            )

        # Status filter
        status_param = self.request.query_params.get("status")

        if status_param == "active":
            queryset = queryset.filter(
                is_active=True
            ).filter(
                Q(expires_at__isnull=True)
                | Q(expires_at__gt=timezone.now())
            ).filter(
                Q(max_clicks__isnull=True)
                | Q(click_count__lt=F("max_clicks"))
            )

        elif status_param == "inactive":
            queryset = queryset.filter(is_active=False)

        elif status_param == "expired":
            queryset = queryset.filter(
                expires_at__isnull=False,
                expires_at__lte=timezone.now(),
            )

        elif status_param == "exhausted":
            queryset = queryset.filter(
                max_clicks__isnull=False,
                click_count__gte=F("max_clicks"),
            )

        # Sorting
        sort = self.request.query_params.get("sort", "newest")

        if sort == "oldest":
            queryset = queryset.order_by("created_at")

        elif sort == "clicks":
            queryset = queryset.order_by("-click_count")

        elif sort == "least_clicks":
            queryset = queryset.order_by("click_count")

        else:
            queryset = queryset.order_by("-created_at")

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class LinkDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = LinkSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Link.objects.filter(user=self.request.user)


@never_cache
@require_GET
def redirect_short_link(request, short_code):
    """
    Redirect an eligible short link using HTTP 302.

    Only GET requests are accepted. Successful redirects increment
    the click counter atomically and record one Click entry.
    """

        # Apply the dedicated anonymous redirect throttle.
    throttle = RedirectAnonRateThrottle()

    if not throttle.allow_request(request, RedirectThrottleScope):
        response = HttpResponse(
            "Too many redirect requests. Please try again later.",
            status=429,
        )

        wait = throttle.wait()

        if wait is not None:
            response["Retry-After"] = str(ceil(wait))

        return response

    link = get_object_or_404(
        Link,
        short_code=short_code,
    )

    now = timezone.now()

    # Safely handle untrusted request headers.
    raw_user_agent = request.META.get("HTTP_USER_AGENT", "")

    user_agent = (
        raw_user_agent[:512]
        if isinstance(raw_user_agent, str)
        else ""
    )

    raw_referrer = request.META.get("HTTP_REFERER", "")
    referrer = get_safe_referrer(raw_referrer)

    parsed = parse_user_agent(user_agent)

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
                raise Http404("Short link not found.")

            if not link.is_active:
                return HttpResponse(
                    "This link is inactive.",
                    status=404,
                )

            if link.is_expired():
                return HttpResponse(
                    "This link has expired.",
                    status=410,
                )

            if link.is_exhausted():
                return HttpResponse(
                    "This link has reached its maximum number of clicks.",
                    status=410,
                )

            return HttpResponse(
                "This link is currently unavailable.",
                status=410,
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

    return HttpResponseRedirect(link.original_url)
