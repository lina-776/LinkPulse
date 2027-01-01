from datetime import timedelta

from django.db.models import Count, F, Q
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.models import Click
from apps.links.models import Link

# ============================================================
# OPENAPI SCHEMAS
# ============================================================

DateCountListSchema = inline_serializer(
    name="AnalyticsDateCount",
    fields={
        "date": serializers.DateField(),
        "count": serializers.IntegerField(),
    },
    many=True,
)

TopLinksListSchema = inline_serializer(
    name="AnalyticsTopLink",
    fields={
        "id": serializers.IntegerField(),
        "short_code": serializers.CharField(),
        "original_url": serializers.URLField(),
        "click_count": serializers.IntegerField(),
    },
    many=True,
)

RecentDashboardClicksSchema = inline_serializer(
    name="AnalyticsRecentDashboardClick",
    fields={
        "id": serializers.IntegerField(),
        "clicked_at": serializers.DateTimeField(),
        "browser": serializers.CharField(),
        "device_category": serializers.CharField(),
        "operating_system": serializers.CharField(),
        "referrer": serializers.URLField(
            allow_null=True,
            allow_blank=True,
        ),
        "link__short_code": serializers.CharField(),
    },
    many=True,
)
CountryBreakdownSchema = inline_serializer(
    name="AnalyticsCountryBreakdown",
    fields={
        "country": serializers.CharField(),
        "count": serializers.IntegerField(),
    },
    many=True,
)

DashboardResponseSchema = inline_serializer(
    name="AnalyticsDashboardResponse",
    fields={
        "total_links": serializers.IntegerField(),
        "active_links": serializers.IntegerField(),
        "expired_links": serializers.IntegerField(),
        "total_clicks": serializers.IntegerField(),
        "clicks_over_time": DateCountListSchema,
        "top_links": TopLinksListSchema,
        "recent_clicks": RecentDashboardClicksSchema,
        "country_breakdown": CountryBreakdownSchema,
    },
)

LinkSummarySchema = inline_serializer(
    name="AnalyticsLinkSummary",
    fields={
        "id": serializers.IntegerField(),
        "short_code": serializers.CharField(),
        "original_url": serializers.URLField(),
        "is_active": serializers.BooleanField(),
        "expires_at": serializers.DateTimeField(allow_null=True),
        "created_at": serializers.DateTimeField(),
    },
)

DeviceBreakdownSchema = inline_serializer(
    name="AnalyticsDeviceBreakdown",
    fields={
        "device_category": serializers.CharField(),
        "count": serializers.IntegerField(),
    },
    many=True,
)

BrowserBreakdownSchema = inline_serializer(
    name="AnalyticsBrowserBreakdown",
    fields={
        "browser": serializers.CharField(),
        "count": serializers.IntegerField(),
    },
    many=True,
)

OSBreakdownSchema = inline_serializer(
    name="AnalyticsOSBreakdown",
    fields={
        "operating_system": serializers.CharField(),
        "count": serializers.IntegerField(),
    },
    many=True,
)

ReferrerBreakdownSchema = inline_serializer(
    name="AnalyticsReferrerBreakdown",
    fields={
        "referrer": serializers.URLField(
            allow_null=True,
            allow_blank=True,
        ),
        "count": serializers.IntegerField(),
    },
    many=True,
)

RecentLinkClicksSchema = inline_serializer(
    name="AnalyticsRecentLinkClick",
    fields={
        "id": serializers.IntegerField(),
        "clicked_at": serializers.DateTimeField(),
        "browser": serializers.CharField(),
        "device_category": serializers.CharField(),
        "operating_system": serializers.CharField(),
        "referrer": serializers.URLField(
            allow_null=True,
            allow_blank=True,
        ),
    },
    many=True,
)

LinkAnalyticsResponseSchema = inline_serializer(
    name="LinkAnalyticsResponse",
    fields={
        "link": LinkSummarySchema,
        "total_clicks": serializers.IntegerField(),
        "clicks_over_time": DateCountListSchema,
        "device_breakdown": DeviceBreakdownSchema,
        "browser_breakdown": BrowserBreakdownSchema,
        "os_breakdown": OSBreakdownSchema,
        "referrer_breakdown": ReferrerBreakdownSchema,
        "recent_clicks": RecentLinkClicksSchema,
        "country_breakdown": CountryBreakdownSchema,
    },
)


# ============================================================
# DASHBOARD ANALYTICS
# ============================================================


class DashboardAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="analytics_dashboard",
        tags=["Analytics"],
        responses={200: DashboardResponseSchema},
    )
    def get(self, request):
        links = Link.objects.filter(user=request.user)

        total_links = links.count()

        active_links = (
            links.filter(is_active=True)
            .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now()))
            .filter(Q(max_clicks__isnull=True) | Q(click_count__lt=F("max_clicks")))
            .count()
        )

        expired_links = links.filter(
            Q(is_active=False) | Q(expires_at__lte=timezone.now())
        ).count()

        clicks = Click.objects.filter(link__user=request.user)

        total_clicks = clicks.count()

        clicks_over_time = (
            clicks.filter(clicked_at__gte=timezone.now() - timedelta(days=14))
            .annotate(date=TruncDate("clicked_at"))
            .values("date")
            .annotate(count=Count("id"))
            .order_by("date")
        )

        top_links = links.order_by("-click_count")[:5].values(
            "id",
            "short_code",
            "original_url",
            "click_count",
        )

        recent_clicks = (
            clicks.select_related("link")
            .order_by("-clicked_at")[:10]
            .values(
                "id",
                "clicked_at",
                "browser",
                "device_category",
                "operating_system",
                "referrer",
                "link__short_code",
            )
        )
        country_breakdown = (
            clicks.exclude(country="")
            .values("country")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        return Response(
            {
                "total_links": total_links,
                "active_links": active_links,
                "expired_links": expired_links,
                "total_clicks": total_clicks,
                "clicks_over_time": list(clicks_over_time),
                "top_links": list(top_links),
                "recent_clicks": list(recent_clicks),
                "country_breakdown": list(country_breakdown),
            }
        )


# ============================================================
# INDIVIDUAL LINK ANALYTICS
# ============================================================


class LinkAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="analytics_link_detail",
        tags=["Analytics"],
        responses={200: LinkAnalyticsResponseSchema},
    )
    def get(self, request, link_id):
        link = get_object_or_404(
            Link,
            id=link_id,
            user=request.user,
        )

        clicks = Click.objects.filter(link=link)
        total_clicks = clicks.count()

        clicks_over_time = (
            clicks.annotate(date=TruncDate("clicked_at"))
            .values("date")
            .annotate(count=Count("id"))
            .order_by("date")
        )

        device_breakdown = (
            clicks.values("device_category")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        browser_breakdown = (
            clicks.values("browser").annotate(count=Count("id")).order_by("-count")
        )

        os_breakdown = (
            clicks.values("operating_system")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        referrer_breakdown = (
            clicks.values("referrer").annotate(count=Count("id")).order_by("-count")
        )

        recent_clicks = clicks.order_by("-clicked_at")[:10].values(
            "id",
            "clicked_at",
            "browser",
            "device_category",
            "operating_system",
            "referrer",
        )
        country_breakdown = (
            clicks.exclude(country="")
            .values("country")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        return Response(
            {
                "link": {
                    "id": link.id,
                    "short_code": link.short_code,
                    "original_url": link.original_url,
                    "is_active": link.is_active,
                    "expires_at": link.expires_at,
                    "created_at": link.created_at,
                },
                "total_clicks": total_clicks,
                "clicks_over_time": list(clicks_over_time),
                "device_breakdown": list(device_breakdown),
                "browser_breakdown": list(browser_breakdown),
                "os_breakdown": list(os_breakdown),
                "referrer_breakdown": list(referrer_breakdown),
                "recent_clicks": list(recent_clicks),
                "country_breakdown": list(country_breakdown),
            }
        )
