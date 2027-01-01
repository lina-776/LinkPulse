from math import ceil

from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.links.models import Link
from apps.links.serializers import LinkSerializer
from apps.links.services.link_management import (
    filter_user_links,
    get_user_link_queryset,
)
from apps.links.services.redirect import (
    get_safe_referrer,
    process_redirect,
)
from apps.links.throttles import (
    RedirectAnonRateThrottle,
    RedirectThrottleScope,
)


class LinkListCreateView(generics.ListCreateAPIView):
    serializer_class = LinkSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return filter_user_links(
            user=self.request.user,
            search=self.request.query_params.get("search"),
            status=self.request.query_params.get("status"),
            sort=self.request.query_params.get("sort", "newest"),
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class LinkDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = LinkSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_user_link_queryset(self.request.user)


@never_cache
@require_GET
def redirect_short_link(request, short_code):
    """
    Handle the HTTP request for a short-link redirect.

    Throttling and HTTP response handling remain in the view.
    Redirect eligibility and click recording are handled by the service.
    """

    # Preserve the existing anonymous redirect throttle.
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

    # Safely handle untrusted request headers.
    raw_user_agent = request.META.get("HTTP_USER_AGENT", "")

    user_agent = raw_user_agent[:512] if isinstance(raw_user_agent, str) else ""

    raw_referrer = request.META.get("HTTP_REFERER", "")
    referrer = get_safe_referrer(raw_referrer)
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")

    result = process_redirect(
        link,
        user_agent=user_agent,
        referrer=referrer,
        ip=ip,
    )

    if result.status_code is not None:
        if result.status_code == 404:
            raise Http404(result.message)

        return HttpResponse(
            result.message,
            status=result.status_code,
        )

    return HttpResponseRedirect(result.destination_url)
