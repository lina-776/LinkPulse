from django.urls import path

from .views import DashboardAnalyticsView, LinkAnalyticsView
from .worker import click_country

app_name = "analytics"

urlpatterns = [
    path("", DashboardAnalyticsView.as_view(), name="dashboard"),
    path("<int:link_id>/", LinkAnalyticsView.as_view(), name="link-detail"),
    path("worker/click-country/", click_country, name="click-country"),
]
