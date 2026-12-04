from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import AuthLoginAttempt, User


class LoginThrottleTests(TestCase):
    def test_login_throttle_persists_ten_failures_in_database(self):
        phone_number = "+989123456789"
        User.objects.create_user(
            phone_number,
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )

        for _ in range(10):
            response = APIClient().post(
                "/api/v1/auth/login/",
                {"phone_number": phone_number, "password": "incorrect"},
            )
            self.assertEqual(response.status_code, 401)

        attempts = AuthLoginAttempt.objects.filter(client_ip="127.0.0.1")
        self.assertEqual(attempts.count(), 10)

        response = APIClient().post(
            "/api/v1/auth/login/",
            {"phone_number": phone_number, "password": "incorrect"},
        )

        self.assertEqual(response.status_code, 429)
        self.assertGreater(int(response["Retry-After"]), 0)
        self.assertEqual(attempts.count(), 10)

        AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").update(
            created_at=timezone.now() - timedelta(hours=1, seconds=1)
        )
        response = APIClient().post(
            "/api/v1/auth/login/",
            {"phone_number": phone_number, "password": "incorrect"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").count(),
            1,
        )

    def test_successful_logins_do_not_consume_or_hit_throttle_limit(self):
        phone_number = "+989123456789"
        User.objects.create_user(
            phone_number,
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )

        for _ in range(11):
            response = APIClient().post(
                "/api/v1/auth/login/",
                {
                    "phone_number": phone_number,
                    "password": "SecurePassword!123",
                },
            )
            self.assertEqual(response.status_code, 200)

        self.assertFalse(AuthLoginAttempt.objects.exists())
