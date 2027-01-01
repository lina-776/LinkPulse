import base64
import hashlib
import json
import os
import time
from unittest.mock import patch

import jwt
from django.contrib.auth.models import User
from django.test import TestCase

from apps.analytics.models import Click
from apps.links.models import Link

URL = "/api/analytics/worker/click-country/"
KEY = "fake-current-signing-key-for-tests-only"
ENV = {
    "QSTASH_CURRENT_SIGNING_KEY": KEY,
    "QSTASH_NEXT_SIGNING_KEY": "fake-next-signing-key-for-tests-only",
    "QSTASH_WORKER_URL": "https://example.com" + URL,
}


@patch.dict(os.environ, ENV)
class ClickCountryWorkerTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username="worker", password="testpass123")
        link = Link.objects.create(user=user, original_url="https://example.com")
        self.click = Click.objects.create(link=link)
        self.body = json.dumps({"click_id": self.click.pk, "ip": "8.8.8.8"})

    def send(self, body, signature=""):
        return self.client.post(
            URL,
            data=body,
            content_type="application/json",
            headers={"Upstash-Signature": signature},
        )

    def test_unsigned_message_is_rejected(self):
        self.assertEqual(self.send(self.body).status_code, 401)

    @patch("apps.analytics.worker.get_country", return_value="Algeria")
    def test_valid_signature_is_accepted(self, lookup):
        digest = hashlib.sha256(self.body.encode()).digest()
        claims = {
            "iss": "Upstash",
            "sub": ENV["QSTASH_WORKER_URL"],
            "nbf": int(time.time()) - 5,
            "exp": int(time.time()) + 60,
            "body": base64.urlsafe_b64encode(digest).decode(),
        }
        signature = jwt.encode(claims, KEY, algorithm="HS256")

        self.assertEqual(self.send(self.body, signature).status_code, 200)
        self.click.refresh_from_db()
        self.assertEqual(self.click.country, "Algeria")

    @patch("apps.analytics.worker.Receiver")
    def test_invalid_payload_is_rejected(self, receiver):
        self.assertEqual(self.send("not json").status_code, 400)

    @patch("apps.analytics.worker.get_country", side_effect=["Algeria", "France"])
    @patch("apps.analytics.worker.Receiver")
    def test_retry_does_not_duplicate_or_overwrite(self, receiver, lookup):
        self.assertEqual(self.send(self.body).status_code, 200)
        self.assertEqual(self.send(self.body).status_code, 200)

        self.click.refresh_from_db()
        self.assertEqual(self.click.country, "Algeria")
        self.assertEqual(Click.objects.count(), 1)
