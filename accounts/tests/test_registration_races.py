from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import close_old_connections
from django.test import TransactionTestCase
from rest_framework.test import APIClient


class RegistrationRaceTests(TransactionTestCase):
    def test_simultaneous_registration_for_same_phone_returns_one_conflict(self):
        barrier = Barrier(2)

        def register(name):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                response = APIClient().post(
                    "/api/v1/auth/register/",
                    {
                        "phone_number": "09123456789",
                        "first_name": name,
                        "last_name": "Test",
                    },
                    format="json",
                )
                return response.status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(register, ["First", "Second"]))

        self.assertCountEqual(statuses, [201, 400])
