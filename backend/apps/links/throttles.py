from rest_framework.throttling import ScopedRateThrottle


class RedirectThrottleScope:
    """Provide the dedicated scope for public short-link redirects."""

    throttle_scope = "redirect"


class RedirectAnonRateThrottle(ScopedRateThrottle):
    """Throttle anonymous visitors to public short-link redirects."""

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)

        # Authenticated users are not subject to this anonymous throttle.
        if user is not None and user.is_authenticated:
            return None

        return super().get_cache_key(request, view)
