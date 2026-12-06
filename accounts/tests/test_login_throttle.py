from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.db import close_old_connections
from django.test import TestCase
from django.test import TransactionTestCase, override_settings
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
        AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").update(
            created_at=timezone.now() - timedelta(minutes=30)
        )

        response = APIClient().post(
            "/api/v1/auth/login/",
            {"phone_number": phone_number, "password": "incorrect"},
        )

        self.assertEqual(response.status_code, 429)
        retry_after = int(response["Retry-After"])
        self.assertLessEqual(abs(retry_after - 1800), 5)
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

    def test_successes_do_not_count_between_nine_failures_and_lockout(self):
        phone_number = "+989123456789"
        User.objects.create_user(
            phone_number,
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        client = APIClient()

        for _ in range(9):
            response = client.post(
                "/api/v1/auth/login/",
                {"phone_number": phone_number, "password": "incorrect"},
            )
            self.assertEqual(response.status_code, 401)

        for _ in range(3):
            response = client.post(
                "/api/v1/auth/login/",
                {
                    "phone_number": phone_number,
                    "password": "SecurePassword!123",
                },
            )
            self.assertEqual(response.status_code, 200)

        response = client.post(
            "/api/v1/auth/login/",
            {"phone_number": phone_number, "password": "incorrect"},
        )
        self.assertEqual(response.status_code, 401)

        response = client.post(
            "/api/v1/auth/login/",
            {"phone_number": phone_number, "password": "incorrect"},
        )
        self.assertEqual(response.status_code, 429)

        response = client.post(
            "/api/v1/auth/login/",
            {"phone_number": phone_number, "password": "SecurePassword!123"},
        )
        self.assertEqual(response.status_code, 429)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").count(),
            10,
        )

        unverified_phone = "+989123456788"
        User.objects.create_user(
            unverified_phone,
            password="SecurePassword!123",
        )
        response = APIClient().post(
            "/api/v1/auth/login/",
            {
                "phone_number": unverified_phone,
                "password": "SecurePassword!123",
            },
            REMOTE_ADDR="127.0.0.2",
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.2").count(),
            1,
        )


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class LoginThrottleConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.phone_number = "+989123456789"
        User.objects.create_user(
            self.phone_number,
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )

    def run_parallel_failed_logins(self, requests):
        barrier = Barrier(len(requests))

        def login(headers):
            close_old_connections()
            try:
                barrier.wait(timeout=20)
                response = APIClient().post(
                    "/api/v1/auth/login/",
                    {
                        "phone_number": self.phone_number,
                        "password": "incorrect",
                    },
                    **headers,
                )
                return response.status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=len(requests)) as executor:
            return list(executor.map(login, requests))

    def test_forty_parallel_failures_are_atomically_throttled(self):
        statuses = self.run_parallel_failed_logins([{} for _ in range(40)])

        self.assertEqual(statuses.count(401), 10)
        self.assertEqual(statuses.count(429), 30)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").count(),
            10,
        )

    def test_different_forwarded_for_values_do_not_bypass_throttle(self):
        requests = [
            {"HTTP_X_FORWARDED_FOR": f"198.51.100.{index}"}
            for index in range(1, 16)
        ]
        statuses = self.run_parallel_failed_logins(requests)

        self.assertEqual(statuses.count(401), 10)
        self.assertEqual(statuses.count(429), 5)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").count(),
            10,
        )

    def test_long_forwarded_for_header_does_not_cause_server_error(self):
        response = APIClient().post(
            "/api/v1/auth/login/",
            {"phone_number": self.phone_number, "password": "incorrect"},
            HTTP_X_FORWARDED_FOR="x" * 300,
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").count(),
            1,
        )
