from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from apps.links.models import Link
from apps.analytics.models import Click


User = get_user_model()


class LinkPulseWorkflowIntegrationTests(APITestCase):

    def test_complete_user_to_link_analytics_workflow(self):
        # 1. Register a new user.
        registration_response = self.client.post(
            "/api/auth/register/",
            {
                "username": "integrationuser",
                "email": "integration@example.com",
                "password": "Very!StrongPass2026",
                "password2": "Very!StrongPass2026",
            },
            format="json",
        )

        self.assertEqual(
            registration_response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertIn("access", registration_response.data)
        self.assertIn("refresh", registration_response.data)

        self.assertTrue(
            User.objects.filter(username="integrationuser").exists()
        )

        # 2. Authenticate using the registration access token.
        access_token = registration_response.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}"
        )

        # 3. Create a short link.
        create_response = self.client.post(
            "/api/links/",
            {
                "original_url": "https://example.com/integration-test",
                "short_code": "integration1",
            },
            format="json",
        )

        self.assertEqual(
            create_response.status_code,
            status.HTTP_201_CREATED,
        )

        link_id = create_response.data["id"]

        self.assertEqual(
            create_response.data["short_code"],
            "integration1",
        )

        self.assertEqual(create_response.data["click_count"], 0)

        # 4. Retrieve the newly created link.
        list_response = self.client.get("/api/links/")

        self.assertEqual(
            list_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            any(
                item["id"] == link_id
                for item in list_response.data["results"]
            )
        )

        # 5. Visit the short URL.
        redirect_response = self.client.get("/integration1/")

        self.assertEqual(
            redirect_response.status_code,
            status.HTTP_302_FOUND,
        )

        self.assertEqual(
            redirect_response.headers["Location"],
            "https://example.com/integration-test",
        )

        # 6. Verify that the click was recorded.
        link = Link.objects.get(id=link_id)
        link.refresh_from_db()

        self.assertEqual(link.click_count, 1)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            1,
        )

        # 7. Verify that the dashboard reflects the activity.
        dashboard_response = self.client.get("/api/analytics/")

        self.assertEqual(
            dashboard_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            dashboard_response.data["total_links"],
            1,
        )

        self.assertEqual(
            dashboard_response.data["total_clicks"],
            1,
        )

        self.assertEqual(
            dashboard_response.data["recent_clicks"][0][
                "link__short_code"
            ],
            "integration1",
        )

        # 8. Verify individual link analytics.
        link_analytics_response = self.client.get(
            f"/api/analytics/{link_id}/"
        )

        self.assertEqual(
            link_analytics_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            link_analytics_response.data["total_clicks"],
            1,
        )

    def register_and_authenticate(self, username):
        """Register a user and authenticate subsequent requests."""

        response = self.client.post(
            "/api/auth/register/",
            {
                "username": username,
                "email": f"{username}@example.com",
                "password": "Very!StrongPass2026",
                "password2": "Very!StrongPass2026",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )

    def test_expired_link_returns_410_without_recording_click(self):
        # 1. Register and authenticate a user.
        self.register_and_authenticate("expiredintegration")

        # 2. Create a link that has already expired.
        create_response = self.client.post(
            "/api/links/",
            {
                "original_url": "https://example.com/expired",
                "short_code": "expiredtest",
                "expires_at": (
                    timezone.now() - timedelta(minutes=5)
                ).isoformat(),
            },
            format="json",
        )

        self.assertEqual(
            create_response.status_code,
            status.HTTP_201_CREATED,
        )

        link = Link.objects.get(id=create_response.data["id"])

        # 3. Attempt to open the expired link.
        redirect_response = self.client.get("/expiredtest/")

        self.assertEqual(
            redirect_response.status_code,
            status.HTTP_410_GONE,
        )

        # 4. Confirm that the rejected request did not count as a click.
        link.refresh_from_db()

        self.assertEqual(link.click_count, 0)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            0,
        )

    def test_exhausted_link_returns_410_without_extra_click(self):
        # 1. Register and authenticate a user.
        self.register_and_authenticate("quotaintegration")

        # 2. Create a link that allows only one click.
        create_response = self.client.post(
            "/api/links/",
            {
                "original_url": "https://example.com/quota",
                "short_code": "quotatest",
                "max_clicks": 1,
            },
            format="json",
        )

        self.assertEqual(
            create_response.status_code,
            status.HTTP_201_CREATED,
        )

        link = Link.objects.get(id=create_response.data["id"])

        # 3. First request should succeed.
        first_response = self.client.get("/quotatest/")

        self.assertEqual(
            first_response.status_code,
            status.HTTP_302_FOUND,
        )

        # 4. Second request should be rejected.
        second_response = self.client.get("/quotatest/")

        self.assertEqual(
            second_response.status_code,
            status.HTTP_410_GONE,
        )

        # 5. Verify that no extra click was recorded.
        link.refresh_from_db()

        self.assertEqual(link.click_count, 1)

        self.assertEqual(
            Click.objects.filter(link=link).count(),
            1,
        )