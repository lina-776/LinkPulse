
from django.db.models import F, Q
from django.utils import timezone

from apps.links.models import Link


def get_user_link_queryset(user):
    """Return only links owned by the specified user."""
    return Link.objects.filter(user=user)


def filter_user_links(
    user,
    search=None,
    status=None,
    sort="newest",
):
    """
    Return the authenticated user's links with search,
    status filtering and sorting applied.
    """
    queryset = get_user_link_queryset(user)

    # Search by short code or original URL.
    if search:
        queryset = queryset.filter(
            Q(short_code__icontains=search)
            | Q(original_url__icontains=search)
        )

    # Filter by link status.
    if status == "active":
        queryset = queryset.filter(
            is_active=True
        ).filter(
            Q(expires_at__isnull=True)
            | Q(expires_at__gt=timezone.now())
        ).filter(
            Q(max_clicks__isnull=True)
            | Q(click_count__lt=F("max_clicks"))
        )

    elif status == "inactive":
        queryset = queryset.filter(is_active=False)

    elif status == "expired":
        queryset = queryset.filter(
            expires_at__isnull=False,
            expires_at__lte=timezone.now(),
        )

    elif status == "exhausted":
        queryset = queryset.filter(
            max_clicks__isnull=False,
            click_count__gte=F("max_clicks"),
        )

    # Sort results.
    if sort == "oldest":
        queryset = queryset.order_by("created_at")

    elif sort == "clicks":
        queryset = queryset.order_by("-click_count")

    elif sort == "least_clicks":
        queryset = queryset.order_by("click_count")

    else:
        queryset = queryset.order_by("-created_at")

    return queryset


def is_short_code_available(short_code, instance=None):
    """Check whether a custom short code is available."""
    if not short_code:
        return True

    queryset = Link.objects.filter(short_code=short_code)

    if instance:
        queryset = queryset.exclude(pk=instance.pk)

    return not queryset.exists()


def user_has_destination(user, original_url, instance=None):
    """Check whether the user already has a link for this destination."""
    queryset = Link.objects.filter(
        user=user,
        original_url=original_url,
    )

    if instance:
        queryset = queryset.exclude(pk=instance.pk)

    return queryset.exists()


def create_user_link(validated_data):
    """Create a link using already-validated serializer data."""
    data = dict(validated_data)
    user = data.pop("user")

    return Link.objects.create(
        user=user,
        **data,
    )
