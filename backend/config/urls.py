from django.contrib import admin
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from apps.links.views import redirect_short_link


def health_check(request):
    """Check whether the application and database are available."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

    except DatabaseError:
        return JsonResponse(
            {
                "service": "LinkPulse API",
                "status": "error",
                "database": "unavailable",
            },
            status=503,
        )

    return JsonResponse(
        {
            "service": "LinkPulse API",
            "status": "ok",
            "database": "connected",
        }
    )


def api_root(request):
    """Return API information and available endpoint locations."""
    return JsonResponse(
        {
            "service": "LinkPulse API",
            "status": "ok",
            "version": "1.0.0",
            "endpoints": {
                "auth": "/api/auth/",
                "links": "/api/links/",
                "analytics": "/api/analytics/",
                "health": "/api/health/",
                "schema": "/api/schema/",
                "swagger": "/api/docs/",
                "redoc": "/api/redoc/",
                "admin": "/admin/",
            },
        }
    )


urlpatterns = [
    path("", api_root, name="api-root"),
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.users.urls")),
    path("api/links/", include("apps.links.urls")),
    path("api/analytics/", include("apps.analytics.urls")),
    path("api/health/", health_check, name="health-check"),
    # Root-level aliases required by the project specification.
    path("health", health_check, name="health-check-root"),
    path("health/", health_check, name="health-check-root-slash"),
    path(
        "docs",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui-root",
    ),
    path(
        "docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui-root-slash",
    ),
    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema",
    ),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
    path(
        "<str:short_code>/",
        redirect_short_link,
        name="short-link-redirect",
    ),
    path(
        "<str:short_code>",
        redirect_short_link,
        name="short-link-redirect-legacy",
    ),
]
