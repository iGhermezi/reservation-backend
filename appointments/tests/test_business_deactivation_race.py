from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from threading import Event
from time import sleep

from django.db import close_old_connections, connection, transaction
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import User
from appointments.services.create_booking import BookingValidationError, create_booking
from businesses.models import Business, Membership
from catalog.models import Provider, Service, WorkingHour


class BusinessDeactivationRaceTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "+989120000301",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Business lock race",
            slug="business-deactivation-race",
            city="Tehran",
        )
        Membership.objects.create(
            user=self.user,
            business=self.business,
            role=Membership.Role.OWNER,
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Business race provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Business race service",
            price=100000,
            duration_minutes=30,
            step_minutes=30,
        )
        self.service.providers.add(self.provider)
        self.day = timezone.localdate() + timedelta(days=7)
        weekday = (self.day.weekday() + 2) % 7
        WorkingHour.objects.create(
            provider=self.provider,
            weekday=weekday,
            start_time=time(9),
            end_time=time(12),
        )
        self.start_at = timezone.make_aware(
            datetime.combine(self.day, time(10))
        )

    def test_booking_waiting_for_business_deactivation_is_rejected(self):
        business_query_started = Event()
        query_uses_for_update = Event()

        def book():
            close_old_connections()
            try:
                def observe_business_query(execute, sql, params, many, context):
                    if "businesses_business" in sql:
                        business_query_started.set()
                        if "FOR UPDATE" in sql.upper():
                            query_uses_for_update.set()
                    return execute(sql, params, many, context)

                with connection.execute_wrapper(observe_business_query):
                    try:
                        create_booking(
                            customer=self.user,
                            provider_id=self.provider.pk,
                            service=self.service,
                            start_at=self.start_at,
                        )
                    except BookingValidationError:
                        return "rejected"
                    return "created"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=1) as executor:
            with transaction.atomic():
                Business.objects.select_for_update().get(pk=self.business.pk)
                Business.objects.filter(pk=self.business.pk).update(is_active=False)
                future = executor.submit(book)
                self.assertTrue(business_query_started.wait(timeout=5))
                sleep(0.15)
                self.assertTrue(query_uses_for_update.is_set())
                self.assertFalse(future.done())

            self.assertEqual(future.result(timeout=15), "rejected")
