from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from threading import Barrier

from django.db import close_old_connections
from django.http import Http404
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.test import APIClient

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business
from catalog.models import Provider, Service, WorkingHour
from catalog.serializers.service import ServiceSerializer
from catalog.tests.test_helpers import CatalogGuardTestMixin
from appointments.services.create_booking import SlotTakenError, create_booking


class ServiceGuardTests(CatalogGuardTestMixin, TestCase):
    def test_patch_deactivation_with_confirmed_appointment_is_rejected(self):
        self.make_appointment()
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.patch(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.service.refresh_from_db()
        self.assertTrue(self.service.is_active)

    def test_put_deactivation_with_confirmed_appointment_is_rejected(self):
        self.make_appointment()
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.put(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/",
            {
                "name": self.service.name,
                "price": self.service.price,
                "duration_type": self.service.duration_type,
                "duration_minutes": self.service.duration_minutes,
                "min_minutes": self.service.min_minutes,
                "max_minutes": self.service.max_minutes,
                "step_minutes": self.service.step_minutes,
                "deposit_amount": self.service.deposit_amount,
                "capacity": self.service.capacity,
                "providers": [self.provider.pk],
                "is_active": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.service.refresh_from_db()
        self.assertTrue(self.service.is_active)

    def test_patch_deactivation_with_active_held_is_rejected(self):
        self.make_appointment(status=Appointment.Status.HELD)
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.patch(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.service.refresh_from_db()
        self.assertTrue(self.service.is_active)

    def test_patch_deactivation_with_only_cancelled_past_and_expired_held_succeeds(self):
        self.make_appointment(status=Appointment.Status.CANCELLED)
        self.make_appointment(day=timezone.localdate() - timedelta(days=2))
        expired = self.make_appointment(status=Appointment.Status.HELD)
        expired.occupies_until = timezone.now() - timedelta(minutes=1)
        expired.save(update_fields=["occupies_until"])
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.patch(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.service.refresh_from_db()
        self.assertFalse(self.service.is_active)

    def test_inactive_service_description_can_change_when_active_name_is_taken(self):
        self.service.name = "same name"
        self.service.is_active = False
        self.service.save(update_fields=["name", "is_active"])
        Service.objects.create(
            business=self.business,
            name="same name",
            price=100000,
            duration_minutes=30,
        )
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.patch(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/",
            {"description": "changed"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

    def test_inactive_service_cannot_reactivate_when_active_name_is_taken(self):
        self.service.name = "same name"
        self.service.is_active = False
        self.service.save(update_fields=["name", "is_active"])
        Service.objects.create(
            business=self.business,
            name="same name",
            price=100000,
            duration_minutes=30,
        )
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.patch(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/",
            {"is_active": True},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.service.refresh_from_db()
        self.assertFalse(self.service.is_active)

    def test_service_delete_with_only_expired_held_appointment_succeeds(self):
        expired = self.make_appointment(status=Appointment.Status.HELD)
        expired.occupies_until = timezone.now() - timedelta(minutes=1)
        expired.save(update_fields=["occupies_until"])
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/"
        )

        self.assertEqual(response.status_code, 204)
        self.service.refresh_from_db()
        self.assertFalse(self.service.is_active)

    def test_service_delete_with_active_held_appointment_is_rejected(self):
        self.make_appointment(status=Appointment.Status.HELD)
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/"
        )

        self.assertEqual(response.status_code, 400)
        self.service.refresh_from_db()
        self.assertTrue(self.service.is_active)

    def test_database_rejects_held_appointment_without_expiry(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_appointment(
                    status=Appointment.Status.HELD,
                    hold_expiry=False,
                )

    def test_capacity_zero_is_rejected_by_service_validation(self):
        serializer = ServiceSerializer(
            data={
                "name": "invalid capacity",
                "price": 100000,
                "duration_type": "fixed",
                "duration_minutes": 30,
                "capacity": 0,
            },
            context={"business": self.business},
        )
        self.assertFalse(serializer.is_valid())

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
        self.service.capacity = 3
        self.service.save(update_fields=["capacity"])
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

        serializer = ServiceSerializer(
            self.service,
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(serializers.ValidationError):
            serializer.save()

    def test_capacity_can_be_reduced_when_only_expired_held_bookings_overlap(self):
        for start_time in (time(10), time(10)):
            appointment = self.make_appointment(
                start_time=start_time,
                status=Appointment.Status.HELD,
            )
            appointment.occupies_until = timezone.now() - timedelta(minutes=1)
            appointment.save(update_fields=["occupies_until"])
        serializer = ServiceSerializer(
            self.service,
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.service.refresh_from_db()
        self.assertEqual(self.service.capacity, 1)

    def test_capacity_reduction_is_blocked_by_active_held_bookings(self):
        self.make_appointment(
            status=Appointment.Status.HELD,
            start_time=time(10),
        )
        self.make_appointment(
            status=Appointment.Status.HELD,
            start_time=time(10),
        )
        serializer = ServiceSerializer(
            self.service,
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(serializers.ValidationError):
            serializer.save()

    def test_capacity_cannot_be_reduced_if_held_expiry_is_null(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_appointment(
                    status=Appointment.Status.HELD,
                    hold_expiry=False,
                )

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

    def test_service_cannot_be_deleted_with_active_appointments(self):
        self.make_appointment()
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/services/{self.service.pk}/"
        )

        self.assertEqual(response.status_code, 400)
        self.service.refresh_from_db()
        self.assertTrue(self.service.is_active)

    def test_inactive_service_can_update_description_without_duplicate_name_error(self):
        self.service.is_active = False
        self.service.save(update_fields=["is_active"])
        serializer = ServiceSerializer(
            self.service,
            data={"description": "Updated description"},
            partial=True,
            context={"business": self.business},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.service.refresh_from_db()
        self.assertEqual(self.service.description, "Updated description")

    def test_update_of_concurrently_deleted_service_raises_not_found(self):
        serializer = ServiceSerializer(
            self.service,
            data={"description": "Updated description"},
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.service.delete()

        with self.assertRaises(Http404):
            serializer.save()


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
        barrier = Barrier(2)
        stale_capacity = Service.objects.get(pk=self.service.pk)
        stale_price = Service.objects.get(pk=self.service.pk)
        capacity_serializer = ServiceSerializer(
            stale_capacity,
            data={"capacity": 1},
            partial=True,
            context={"business": self.business},
        )
        price_serializer = ServiceSerializer(
            stale_price,
            data={"price": 150000},
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(capacity_serializer.is_valid(), capacity_serializer.errors)
        self.assertTrue(price_serializer.is_valid(), price_serializer.errors)

        def update_capacity():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                capacity_serializer.save()
            finally:
                close_old_connections()

        def update_duration():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                price_serializer.save()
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
        self.assertEqual(self.service.price, 150000)

        duration_serializer = ServiceSerializer(
            self.service,
            data={
                "duration_type": Service.DurationType.FLEXIBLE,
                "duration_minutes": None,
                "min_minutes": 30,
                "max_minutes": 30,
                "step_minutes": 15,
            },
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(duration_serializer.is_valid(), duration_serializer.errors)
        with self.assertRaises(serializers.ValidationError):
            duration_serializer.save()


class StaleBookingServiceTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "+989120000010",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Stale booking business",
            slug="stale-booking-service-test",
            city="Tehran",
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Stale booking provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Stale booking service",
            price=100000,
            duration_minutes=30,
            step_minutes=30,
            capacity=2,
        )
        self.service.providers.add(self.provider)

    def test_stale_service_capacity_cannot_allow_second_booking(self):
        stale_service = Service.objects.get(pk=self.service.pk)
        self.service.capacity = 1
        self.service.save(update_fields=["capacity"])

        booking_day = timezone.localdate() + timedelta(days=7)
        weekday = (booking_day.weekday() + 2) % 7
        WorkingHour.objects.create(
            provider=self.provider,
            weekday=weekday,
            start_time=time(9),
            end_time=time(12),
        )
        start_at = timezone.make_aware(
            datetime.combine(booking_day, time(10))
        )
        barrier = Barrier(2)

        def book():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                try:
                    create_booking(
                        customer=self.user,
                        provider_id=self.provider.pk,
                        service=stale_service,
                        start_at=start_at,
                    )
                except SlotTakenError:
                    return "taken"
                return "created"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: book(), range(2)))

        self.assertCountEqual(results, ["created", "taken"])
        self.assertEqual(
            Appointment.objects.filter(
                service=self.service,
                status=Appointment.Status.HELD,
            ).count(),
            1,
        )
