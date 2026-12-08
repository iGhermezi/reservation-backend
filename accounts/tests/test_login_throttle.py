from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier, Event
from time import monotonic, sleep

from django.db import close_old_connections, connection, transaction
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
                return response
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=len(requests)) as executor:
            return list(executor.map(login, requests))

    def test_forty_parallel_failures_are_atomically_throttled(self):
        responses = self.run_parallel_failed_logins([{} for _ in range(40)])
        statuses = [response.status_code for response in responses]

        self.assertEqual(statuses.count(401), 10)
        self.assertEqual(statuses.count(429), 30)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").count(),
            10,
        )
        retry_afters = [
            int(response["Retry-After"])
            for response in responses
            if response.status_code == 429
        ]
        self.assertTrue(retry_afters)
        self.assertTrue(all(0 < value <= 3600 for value in retry_afters))

    def test_different_forwarded_for_values_do_not_bypass_throttle(self):
        requests = [
            {"HTTP_X_FORWARDED_FOR": f"198.51.100.{index}"}
            for index in range(1, 16)
        ]
        statuses = [
            response.status_code
            for response in self.run_parallel_failed_logins(requests)
        ]

        self.assertEqual(statuses.count(401), 10)
        self.assertEqual(statuses.count(429), 5)
        self.assertEqual(
            AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").count(),
            10,
        )

    def test_waiting_login_ignores_attempts_expired_while_waiting_for_lock(self):
        now = timezone.now()
        AuthLoginAttempt.objects.bulk_create(
            [
                AuthLoginAttempt(
                    client_ip="127.0.0.1",
                    created_at=now - timedelta(seconds=3599, milliseconds=500),
                )
                for _ in range(10)
            ]
        )
        AuthLoginAttempt.objects.filter(client_ip="127.0.0.1").update(
            created_at=now - timedelta(seconds=3599, milliseconds=500)
        )
        lock_acquired = Event()
        release_lock = Event()
        request_started = Event()

        def hold_login_lock():
            close_old_connections()
            try:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                            ["accounts:auth-login:127.0.0.1"],
                        )
                    lock_acquired.set()
                    release_lock.wait(timeout=10)
            finally:
                close_old_connections()

        def login():
            close_old_connections()
            try:
                from django.db import connection as thread_connection

                def observe_lock_wait(execute, sql, params, many, context):
                    if "pg_advisory_xact_lock" in sql:
                        request_started.set()
                    return execute(sql, params, many, context)

                with thread_connection.execute_wrapper(observe_lock_wait):
                    return APIClient().post(
                        "/api/v1/auth/login/",
                        {
                            "phone_number": self.phone_number,
                            "password": "incorrect",
                        },
                    )
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            holder = executor.submit(hold_login_lock)
            self.assertTrue(lock_acquired.wait(timeout=5))
            waiter = executor.submit(login)
            self.assertTrue(request_started.wait(timeout=5))
            deadline = monotonic() + 5
            blocked_on_advisory_lock = False
            while monotonic() < deadline:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1
                            FROM pg_stat_activity
                            WHERE pid <> pg_backend_pid()
                              AND wait_event_type = 'Lock'
                              AND query LIKE '%pg_advisory_xact_lock%'
                        )
                        """
                    )
                    blocked_on_advisory_lock = cursor.fetchone()[0]
                if blocked_on_advisory_lock:
                    break
                sleep(0.05)
            self.assertTrue(blocked_on_advisory_lock)
            sleep(1.2)
            release_lock.set()
            response = waiter.result(timeout=15)
            holder.result(timeout=15)

        self.assertEqual(response.status_code, 401)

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
