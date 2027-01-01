from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from apps.analytics.models import Click
from apps.links.models import Link


class CountryStatsTests(TestCase):
    def test_countries_are_counted(self):
        user = User.objects.create_user(username="stats", password="testpass123")
        link = Link.objects.create(user=user, original_url="https://example.com")
        for country in ["Algeria", "Algeria", "France", ""]:
            Click.objects.create(link=link, country=country)
        other = User.objects.create_user(username="other", password="testpass123")
        other_link = Link.objects.create(user=other, original_url="https://example.org")
        Click.objects.create(link=other_link, country="Japan")

        client = APIClient()
        client.force_authenticate(user)
        expected = [
            {"country": "Algeria", "count": 2},
            {"country": "France", "count": 1},
        ]

        for url in ["/api/analytics/", f"/api/analytics/{link.pk}/"]:
            response = client.get(url)
            self.assertEqual(response.data["country_breakdown"], expected)
