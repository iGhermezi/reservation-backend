from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from threading import Barrier

from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework import serializers

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business
from catalog.models import Provider, Service, TimeOff, WorkingHour
from catalog.serializers.service import ServiceSerializer
from catalog.serializers.working_hour import (
    TimeOffSerializer,
    WorkingHourSerializer,
)
from catalog.views.provider import ProviderViewSet


class CatalogGuardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "+989120000001",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Test business",
            slug="catalog-guard-test",
            city="Tehran",
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Test provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Test service",
            price=100000,
            duration_minutes=30,
            step_minutes=30,
            capacity=2,
        )
        self.service.providers.add(self.provider)

    def future_day(self):
        return timezone.localdate() + timedelta(days=7)

    def make_appointment(
        self, *, service=None, provider=None, day=None, start_time=time(10), duration=30
    ):
        service = service or self.service
        provider = provider or self.provider
        day = day or self.future_day()
        start_at = timezone.make_aware(datetime.combine(day, start_time))
        end_at = start_at + timedelta(minutes=duration)
        return Appointment.objects.create(
            business=self.business,
            customer=self.user,
            provider=provider,
            service=service,
            start_at=start_at,
            end_at=end_at,
            duration_minutes=duration,
            price_final=100000,
            deposit_amount=0,
            status=Appointment.Status.CONFIRMED,
        )

    def test_working_hour_edit_cannot_leave_confirmed_appointment_outside_hours(self):
        day = self.future_day()
        weekday = (day.weekday() + 2) % 7
        working_hour = WorkingHour.objects.create(
            provider=self.provider,
            weekday=weekday,
            start_time=time(9),
            end_time=time(12),
        )
        self.make_appointment(day=day)

        serializer = WorkingHourSerializer(
            working_hour,
            data={
                "weekday": weekday,
                "start_time": time(9),
                "end_time": time(9, 30),
            },
            context={"provider": self.provider},
        )

        self.assertFalse(serializer.is_valid())

    def test_time_off_edit_cannot_cover_confirmed_appointment(self):
        day = self.future_day()
        time_off = TimeOff.objects.create(
            provider=self.provider,
            date=day,
            start_time=time(12),
            end_time=time(13),
        )
        self.make_appointment(day=day)

        serializer = TimeOffSerializer(
            time_off,
            data={
                "date": day.isoformat(),
                "start_time": "09:30",
                "end_time": "10:30",
            },
            context={"provider": self.provider},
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

        self.assertFalse(serializer.is_valid())
        self.assertIn("capacity", serializer.errors)

    def test_duration_cannot_become_incompatible_with_booked_appointment(self):
        self.make_appointment()
        serializer = ServiceSerializer(
            self.service,
            data={"duration_minutes": 60},
            partial=True,
            context={"business": self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("duration_minutes", serializer.errors)

    def test_service_cannot_remove_provider_with_active_bookings(self):
        self.make_appointment()
        serializer = ServiceSerializer(
            self.service,
            data={"providers": []},
            partial=True,
            context={"business": self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("providers", serializer.errors)

    def test_inactive_provider_cannot_be_assigned_to_service(self):
        inactive_provider = Provider.objects.create(
            business=self.business,
            display_name="Inactive provider",
            is_active=False,
        )
        serializer = ServiceSerializer(
            self.service,
            data={"providers": [inactive_provider.pk]},
            partial=True,
            context={"business": self.business},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("providers", serializer.errors)

    def test_provider_with_active_appointments_cannot_be_deactivated(self):
        self.make_appointment()

        with self.assertRaises(ValidationError):
            ProviderViewSet().perform_destroy(self.provider)

        self.provider.refresh_from_db()
        self.assertTrue(self.provider.is_active)
        self.assertTrue(self.service.providers.filter(pk=self.provider.pk).exists())


class WorkingHourConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.business = Business.objects.create(
            name="Concurrent business",
            slug="working-hour-race-test",
            city="Tehran",
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Concurrent provider",
        )

    def test_simultaneous_overlapping_working_hours_only_allow_one_create(self):
        barrier = Barrier(2)
        provider_id = self.provider.pk

        def create_working_hour(start_time, end_time):
            close_old_connections()
            try:
                provider = Provider.objects.get(pk=provider_id)
                serializer = WorkingHourSerializer(
                    data={
                        "weekday": 0,
                        "start_time": start_time,
                        "end_time": end_time,
                    },
                    context={"provider": provider},
                )
                if not serializer.is_valid():
                    return "invalid"

                barrier.wait(timeout=10)
                try:
                    serializer.save()
                except serializers.ValidationError:
                    return "overlap"
                return "created"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(
                executor.map(
                    lambda interval: create_working_hour(*interval),
                    [(time(9), time(10)), (time(9, 30), time(10, 30))],
                )
            )

        self.assertCountEqual(results, ["created", "overlap"])
        self.assertEqual(
            WorkingHour.objects.filter(provider=self.provider).count(),
            1,
        )
