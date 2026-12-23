from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from threading import Event
from time import monotonic, sleep
from unittest.mock import patch

from django.db import close_old_connections, connection
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import User
from appointments.models import Appointment
from appointments.services.create_booking import (
    BookingValidationError,
    SlotTakenError,
    create_booking,
)
from businesses.models import Business
from catalog.models import Provider, Service, WorkingHour
from catalog.serializers.service import (
    ServiceSerializer,
    _validate_existing_appointments,
)
from catalog.serializers.provider import ProviderSerializer
from catalog.serializers.working_hour import WorkingHourSerializer
from catalog.views.provider import ProviderViewSet
from catalog.views.schedule import WorkingHourViewSet
from catalog.views.service import ServiceViewSet


class LockedResourceBookingRaceTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "+989120000201",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Lock race business",
            slug="locked-booking-race",
            city="Tehran",
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Lock race provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Lock race service",
            price=100000,
            duration_minutes=30,
            step_minutes=30,
            capacity=2,
        )
        self.service.providers.add(self.provider)
        self.day = timezone.localdate() + timedelta(days=7)
        self.weekday = (self.day.weekday() + 2) % 7
        self.start_at = timezone.make_aware(
            datetime.combine(self.day, time(10))
        )
        self.working_hour = WorkingHour.objects.create(
            provider=self.provider,
            weekday=self.weekday,
            start_time=time(9),
            end_time=time(12),
        )

    def make_confirmed_booking(self, duration=30):
        return Appointment.objects.create(
            business=self.business,
            customer=self.user,
            provider=self.provider,
            service=self.service,
            start_at=self.start_at,
            end_at=self.start_at + timedelta(minutes=duration),
            duration_minutes=duration,
            price_final=100000,
            deposit_amount=0,
            status=Appointment.Status.CONFIRMED,
        )

    def locked_race(self, update_operation, booking_operation):
        entered_locked_validation = Event()
        release_update = Event()
        booking_started = Event()

        def pause_after_validation(*args, **kwargs):
            entered_locked_validation.set()
            if not release_update.wait(timeout=10):
                raise TimeoutError("test did not release the update lock")

        def update():
            close_old_connections()
            try:
                update_operation(pause_after_validation)
            finally:
                close_old_connections()

        def book():
            close_old_connections()
            try:
                booking_started.set()
                return booking_operation()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            update_future = executor.submit(update)
            self.assertTrue(entered_locked_validation.wait(timeout=10))
            booking_future = executor.submit(book)
            self.assertTrue(booking_started.wait(timeout=5))
            self.assertTrue(
                self.wait_for_database_lock(),
                "booking never waited for the locked row",
            )
            release_update.set()
            update_future.result(timeout=20)
            return booking_future.result(timeout=20)

    def book_same_slot(self):
        try:
            create_booking(
                customer=self.user,
                provider_id=self.provider.pk,
                service=self.service,
                start_at=self.start_at,
            )
        except (BookingValidationError, SlotTakenError):
            return "rejected"
        return "created"

    def wait_for_database_lock(self):
        deadline = monotonic() + 3
        while monotonic() < deadline:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM pg_stat_activity
                        WHERE pid <> pg_backend_pid()
                          AND wait_event_type = 'Lock'
                          AND state = 'active'
                    )
                    """
                )
                if cursor.fetchone()[0]:
                    return True
            sleep(0.05)
        return False

    def test_capacity_update_lock_serializes_booking(self):
        self.make_confirmed_booking()
        serializer = ServiceSerializer(
            Service.objects.get(pk=self.service.pk),
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        def update_operation(pause):
            def validate(*args, **kwargs):
                _validate_existing_appointments(*args, **kwargs)
                pause()

            with patch(
                "catalog.serializers.service._validate_existing_appointments",
                side_effect=validate,
            ):
                serializer.save()

        result = self.locked_race(update_operation, self.book_same_slot)

        self.assertEqual(result, "rejected")

    def test_provider_deactivation_lock_serializes_booking(self):
        provider_serializer = ProviderSerializer(
            Provider.objects.get(pk=self.provider.pk),
            data={"is_active": False},
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(provider_serializer.is_valid(), provider_serializer.errors)

        def update_operation(pause):
            from appointments.services.active_appointments import active_appointments as real_active

            def active(*args, **kwargs):
                result = real_active(*args, **kwargs)
                pause()
                return result

            with patch("catalog.views.provider.active_appointments", side_effect=active):
                ProviderViewSet().perform_update(provider_serializer)

        result = self.locked_race(update_operation, self.book_same_slot)

        self.assertEqual(result, "rejected")

    def test_working_hour_delete_lock_serializes_booking(self):
        def update_operation(pause):
            from catalog.serializers.working_hour import (
                has_active_appointment_in_working_hour as real_check,
            )

            def check(*args, **kwargs):
                result = real_check(*args, **kwargs)
                pause()
                return result

            with patch(
                "catalog.views.schedule.has_active_appointment_in_working_hour",
                side_effect=check,
            ):
                view = WorkingHourViewSet()
                view.perform_destroy(
                    WorkingHour.objects.get(pk=self.working_hour.pk)
                )

        result = self.locked_race(update_operation, self.book_same_slot)

        self.assertEqual(result, "rejected")

    def test_service_deactivation_lock_serializes_booking(self):
        def update_operation(pause):
            from catalog.serializers.service import (
                active_service_appointments as real_active,
            )

            def active(*args, **kwargs):
                result = real_active(*args, **kwargs)
                pause()
                return result

            with patch(
                "catalog.views.service.active_service_appointments",
                side_effect=active,
            ):
                ServiceViewSet().perform_destroy(
                    Service.objects.get(pk=self.service.pk)
                )

        result = self.locked_race(update_operation, self.book_same_slot)

        self.assertEqual(result, "rejected")

    def test_capacity_then_flexible_update_uses_latest_locked_capacity(self):
        self.service.capacity = 2
        self.service.save(update_fields=["capacity"])
        self.make_confirmed_booking(duration=45)
        capacity_serializer = ServiceSerializer(
            Service.objects.get(pk=self.service.pk),
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )
        flexible_serializer = ServiceSerializer(
            Service.objects.get(pk=self.service.pk),
            data={
                "duration_type": Service.DurationType.FLEXIBLE,
                "duration_minutes": None,
                "min_minutes": 30,
                "max_minutes": 60,
                "step_minutes": 15,
            },
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(capacity_serializer.is_valid(), capacity_serializer.errors)
        self.assertTrue(flexible_serializer.is_valid(), flexible_serializer.errors)
        entered_locked_validation = Event()
        release_update = Event()

        def update_capacity():
            close_old_connections()
            try:
                from catalog.serializers.service import (
                    _validate_existing_appointments as original,
                )

                def validate(*args, **kwargs):
                    original(*args, **kwargs)
                    entered_locked_validation.set()
                    if not release_update.wait(timeout=10):
                        raise TimeoutError("test did not release the update lock")

                with patch(
                    "catalog.serializers.service._validate_existing_appointments",
                    side_effect=validate,
                ):
                    capacity_serializer.save()
            finally:
                close_old_connections()

        def update_flexible():
            close_old_connections()
            try:
                flexible_started.set()
                flexible_serializer.save()
            finally:
                close_old_connections()

        flexible_started = Event()
        with ThreadPoolExecutor(max_workers=2) as executor:
            capacity_future = executor.submit(update_capacity)
            self.assertTrue(entered_locked_validation.wait(timeout=10))
            flexible_future = executor.submit(update_flexible)
            self.assertTrue(flexible_started.wait(timeout=5))
            self.assertTrue(
                self.wait_for_database_lock(),
                "flexible update never waited for the service row lock",
            )
            release_update.set()
            capacity_future.result(timeout=20)
            flexible_future.result(timeout=20)

        self.service.refresh_from_db()
        self.assertEqual(self.service.capacity, 1)
        self.assertEqual(self.service.duration_type, Service.DurationType.FLEXIBLE)
