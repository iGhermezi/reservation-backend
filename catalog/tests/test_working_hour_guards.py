from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from threading import Barrier

from django.db import close_old_connections, IntegrityError, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework import serializers
from rest_framework.test import APIClient

from businesses.models import Business
from appointments.models import Appointment
from catalog.models import Provider, TimeOff, WorkingHour
from catalog.serializers.working_hour import (
    TimeOffSerializer,
    WorkingHourSerializer,
)
from catalog.tests.test_helpers import CatalogGuardTestMixin


class WorkingHourGuardTests(CatalogGuardTestMixin, TestCase):
    def delete_working_hour(self, day, *, appointment_status=None, past=False, wrong_weekday=False):
        appointment_day = (
            timezone.localdate() - timedelta(days=7)
            if past
            else day
        )
        appointment_weekday = (appointment_day.weekday() + 2) % 7
        weekday = (
            (appointment_weekday + 1) % 7
            if wrong_weekday
            else appointment_weekday
        )
        working_hour = WorkingHour.objects.create(
            provider=self.provider,
            weekday=weekday,
            start_time=time(9),
            end_time=time(12),
        )
        if appointment_status is not None:
            appointment = self.make_appointment(
                day=appointment_day,
                status=appointment_status,
            )
            if appointment_status == Appointment.Status.HELD:
                appointment.occupies_until = timezone.now() - timedelta(minutes=1)
                appointment.save(update_fields=["occupies_until"])
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/"
            f"{self.provider.pk}/working-hours/{working_hour.pk}/"
        )
        return response, working_hour

    def test_working_hour_delete_allowed_with_only_cancelled_appointment(self):
        response, working_hour = self.delete_working_hour(
            self.future_day(),
            appointment_status=Appointment.Status.CANCELLED,
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(WorkingHour.objects.filter(pk=working_hour.pk).exists())

    def test_working_hour_delete_allowed_with_only_past_appointment(self):
        response, working_hour = self.delete_working_hour(
            self.future_day(),
            past=True,
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(WorkingHour.objects.filter(pk=working_hour.pk).exists())

    def test_working_hour_delete_allowed_with_only_expired_held_appointment(self):
        response, working_hour = self.delete_working_hour(
            self.future_day(),
            appointment_status=Appointment.Status.HELD,
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(WorkingHour.objects.filter(pk=working_hour.pk).exists())

    def test_working_hour_delete_allowed_when_appointment_is_other_weekday(self):
        response, working_hour = self.delete_working_hour(
            self.future_day(),
            appointment_status=Appointment.Status.CONFIRMED,
            wrong_weekday=True,
        )
        self.assertEqual(response.status_code, 204)
        self.assertFalse(WorkingHour.objects.filter(pk=working_hour.pk).exists())

    def test_working_hour_delete_rejected_for_active_held_appointment(self):
        day = self.future_day()
        weekday = (day.weekday() + 2) % 7
        working_hour = WorkingHour.objects.create(
            provider=self.provider,
            weekday=weekday,
            start_time=time(9),
            end_time=time(12),
        )
        self.make_appointment(day=day, status=Appointment.Status.HELD)
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/"
            f"{self.provider.pk}/working-hours/{working_hour.pk}/"
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(WorkingHour.objects.filter(pk=working_hour.pk).exists())

    def test_database_rejects_held_appointment_without_expiry(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_appointment(
                    status=Appointment.Status.HELD,
                    hold_expiry=False,
                )
    def test_database_rejects_orm_overlap(self):
        WorkingHour.objects.create(
            provider=self.provider,
            weekday=0,
            start_time=time(9),
            end_time=time(11),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                WorkingHour.objects.create(
                    provider=self.provider,
                    weekday=0,
                    start_time=time(10),
                    end_time=time(12),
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

    def test_moving_time_off_cannot_cover_a_second_appointment(self):
        day = self.future_day()
        time_off = TimeOff.objects.create(
            provider=self.provider,
            date=day,
            start_time=time(10),
            end_time=time(11),
        )
        self.make_appointment(day=day, start_time=time(10))
        self.make_appointment(day=day, start_time=time(12))
        serializer = TimeOffSerializer(
            time_off,
            data={
                "date": day.isoformat(),
                "start_time": "11:30",
                "end_time": "12:30",
            },
            context={"provider": self.provider},
        )

        self.assertFalse(serializer.is_valid())

    def test_working_hour_delete_with_overlapping_confirmed_appointment_is_rejected(self):
        day = self.future_day()
        working_hour = WorkingHour.objects.create(
            provider=self.provider,
            weekday=(day.weekday() + 2) % 7,
            start_time=time(9),
            end_time=time(12),
        )
        self.make_appointment(day=day)
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/"
            f"{self.provider.pk}/working-hours/{working_hour.pk}/"
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(WorkingHour.objects.filter(pk=working_hour.pk).exists())

    def test_existing_time_off_overlap_remains_allowed_when_interval_expands(self):
        day = self.future_day()
        time_off = TimeOff.objects.create(
            provider=self.provider,
            date=day,
            start_time=time(10),
            end_time=time(11),
        )
        self.make_appointment(day=day)
        serializer = TimeOffSerializer(
            time_off,
            data={
                "date": day.isoformat(),
                "start_time": "09:30",
                "end_time": "11:30",
            },
            context={"provider": self.provider},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()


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

    def test_simultaneous_working_hour_updates_cannot_create_overlap(self):
        first = WorkingHour.objects.create(
            provider=self.provider,
            weekday=0,
            start_time=time(9),
            end_time=time(10),
        )
        second = WorkingHour.objects.create(
            provider=self.provider,
            weekday=1,
            start_time=time(10),
            end_time=time(11),
        )
        barrier = Barrier(2)
        first_serializer = WorkingHourSerializer(
            first,
            data={
                "weekday": 2,
                "start_time": time(9),
                "end_time": time(10, 30),
            },
            context={"provider": self.provider},
        )
        second_serializer = WorkingHourSerializer(
            second,
            data={
                "weekday": 2,
                "start_time": time(9, 30),
                "end_time": time(11),
            },
            context={"provider": self.provider},
        )
        self.assertTrue(first_serializer.is_valid(), first_serializer.errors)
        self.assertTrue(second_serializer.is_valid(), second_serializer.errors)

        def update(serializer):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                try:
                    serializer.save()
                except serializers.ValidationError:
                    return "overlap"
                return "updated"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(update, [first_serializer, second_serializer]))

        self.assertCountEqual(results, ["updated", "overlap"])
        intervals = list(
            WorkingHour.objects.filter(provider=self.provider, weekday=2)
            .order_by("start_time")
            .values_list("start_time", "end_time")
        )
        self.assertEqual(len(intervals), 1)
