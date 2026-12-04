from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from threading import Barrier, Event

from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework import serializers

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business
from catalog.models import Provider, Service
from catalog.serializers.service import ServiceSerializer
from catalog.tests.test_helpers import CatalogGuardTestMixin


class ServiceGuardTests(CatalogGuardTestMixin, TestCase):
    def test_capacity_cannot_drop_below_overlapping_bookings_per_provider(self):
        self.make_appointment()
        self.make_appointment()
        serializer = ServiceSerializer(
            self.service,
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(serializers.ValidationError) as raised:
            serializer.save()
        self.assertIn("capacity", raised.exception.detail)

    def test_capacity_equal_to_maximum_provider_concurrency_is_allowed(self):
        self.make_appointment()
        self.make_appointment()
        serializer = ServiceSerializer(
            self.service,
            data={"capacity": 2},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.service.refresh_from_db()
        self.assertEqual(self.service.capacity, 2)

    def test_duration_cannot_become_incompatible_with_booked_appointment(self):
        self.make_appointment()
        serializer = ServiceSerializer(
            self.service,
            data={"duration_minutes": 60},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(serializers.ValidationError) as raised:
            serializer.save()
        self.assertIn("duration_minutes", raised.exception.detail)

    def test_compatible_flexible_duration_range_can_expand(self):
        self.service.capacity = 1
        self.service.save(update_fields=["capacity"])
        self.make_appointment(duration=45)
        serializer = ServiceSerializer(
            self.service,
            data={
                "duration_type": Service.DurationType.FLEXIBLE,
                "duration_minutes": None,
                "min_minutes": 30,
                "max_minutes": 75,
                "step_minutes": 15,
            },
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.service.refresh_from_db()
        self.assertEqual(self.service.max_minutes, 75)

    def test_service_cannot_remove_provider_with_active_bookings(self):
        self.make_appointment()
        serializer = ServiceSerializer(
            self.service,
            data={"providers": []},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(serializers.ValidationError) as raised:
            serializer.save()
        self.assertIn("providers", raised.exception.detail)

    def test_service_can_remove_provider_with_only_cancelled_or_past_appointments(self):
        self.make_appointment(status=Appointment.Status.CANCELLED)
        self.make_appointment(
            day=timezone.localdate() - timedelta(days=7),
        )
        serializer = ServiceSerializer(
            self.service,
            data={"providers": []},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertFalse(self.service.providers.filter(pk=self.provider.pk).exists())


class ServiceUpdateConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "+989120000009",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Concurrent service business",
            slug="concurrent-service-test",
            city="Tehran",
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Concurrent service provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Concurrent service",
            price=100000,
            duration_minutes=30,
            step_minutes=15,
            capacity=2,
        )
        self.service.providers.add(self.provider)
        start_at = timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=7), time(10))
        )
        Appointment.objects.create(
            business=self.business,
            customer=self.user,
            provider=self.provider,
            service=self.service,
            start_at=start_at,
            end_at=start_at + timedelta(minutes=45),
            duration_minutes=45,
            price_final=100000,
            deposit_amount=0,
            status=Appointment.Status.CONFIRMED,
        )

    def test_concurrent_independent_updates_survive_and_validate_latest_state(self):
        capacity_changed = Event()
        barrier = Barrier(2)
        stale_capacity = Service.objects.get(pk=self.service.pk)
        stale_duration = Service.objects.get(pk=self.service.pk)
        capacity_serializer = ServiceSerializer(
            stale_capacity,
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )
        duration_serializer = ServiceSerializer(
            stale_duration,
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
        self.assertTrue(duration_serializer.is_valid(), duration_serializer.errors)

        def update_capacity():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                capacity_serializer.save()
                capacity_changed.set()
            finally:
                close_old_connections()

        def update_duration():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                if not capacity_changed.wait(timeout=10):
                    raise TimeoutError("capacity update did not finish")
                duration_serializer.save()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(update_capacity),
                executor.submit(update_duration),
            ]
            for future in futures:
                future.result(timeout=30)

        self.service.refresh_from_db()
        self.assertEqual(self.service.capacity, 1)
        self.assertEqual(self.service.duration_type, Service.DurationType.FLEXIBLE)
        self.assertEqual(self.service.max_minutes, 60)
