from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from appointments.models import Appointment, AppointmentLog
from appointments.serializers.appointment import AppointmentSerializer
from appointments.services.cancel_booking import (
    CancelValidationError,
    cancel_appointment,
)
from appointments.services.create_booking import (
    BookingValidationError,
    create_booking,
)
from appointments.services.custom_fields import (
    calculate_final_price,
    validate_custom_values,
)
from appointments.services.reschedule_booking import (
    RescheduleValidationError,
    reschedule_appointment,
)
from businesses.models import Business
from catalog.models import CustomFieldDefinition, Provider, Service, ServiceAddon, WorkingHour
from scheduling.services.free_slots import get_free_slots

User = get_user_model()


class BookingCompleteTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "+989120000001", password="SecurePassword!123"
        )
        self.other_user = User.objects.create_user(
            "+989120000002", password="SecurePassword!123"
        )
        self.business = Business.objects.create(
            name="کلینیک تست", slug="test-clinic", city="کرمان"
        )
        self.provider = Provider.objects.create(
            business=self.business, display_name="دکتر احمدی"
        )
        self.service = Service.objects.create(
            business=self.business,
            name="ویزیت",
            price=100000,
            duration_minutes=30,
            step_minutes=30,
            deposit_amount=50000,
            capacity=1,
        )
        self.service.providers.add(self.provider)
        WorkingHour.objects.create(
            provider=self.provider, weekday=0,  # شنبه
            start_time="09:00", end_time="12:00",
        )
        self.field = CustomFieldDefinition.objects.create(
            service=self.service, key="companions", label="تعداد همراه",
            field_type="number", is_required=True, unit_price=20000,
        )
        self.addon = ServiceAddon.objects.create(
            service=self.service, name="نسخه اضافه", price=30000
        )
        today = timezone.localdate()
        days_until_saturday = (5 - today.weekday()) % 7 or 7
        self.saturday = timezone.make_aware(
            datetime.combine(
                today + timedelta(days=days_until_saturday),
                time(9, 0),
            ),
            timezone.get_current_timezone(),
        )

    def make_booking(self, **kwargs):
        kwargs.setdefault("custom_values", {"companions": 1})
        return create_booking(
            customer=self.user,
            provider_id=self.provider.id,
            service=self.service,
            start_at=self.saturday,
            **kwargs,
        )

    # --- فیلد سفارشی و قیمت ---

    def test_missing_required_field_fails(self):
        with self.assertRaises(ValueError):
            validate_custom_values(self.service, {})

    def test_unknown_field_fails(self):
        with self.assertRaises(ValueError):
            validate_custom_values(self.service, {"companions": 1, "nope": 1})

    def test_wrong_type_fails(self):
        with self.assertRaises(ValueError):
            validate_custom_values(self.service, {"companions": "two"})

    def test_negative_number_fails(self):
        with self.assertRaises(ValueError):
            validate_custom_values(self.service, {"companions": -1})

    def test_float_number_fails(self):
        with self.assertRaises(ValueError):
            validate_custom_values(self.service, {"companions": 1.5})

    def test_price_includes_custom_field_and_addon(self):
        price = calculate_final_price(
            self.service, {"companions": 2}, addon_ids=[self.addon.id]
        )
        self.assertEqual(price, 100000 + 40000 + 30000)

    def test_booking_stores_custom_values_and_deposit_unchanged(self):
        appt = self.make_booking(custom_values={"companions": 2}, addon_ids=[self.addon.id])
        self.assertEqual(appt.price_final, 100000 + 40000 + 30000)
        self.assertEqual(appt.deposit_amount, 50000)
        self.assertEqual(appt.custom_values, {"companions": 2})

    # --- لغو ---

    def test_cancel_more_than_24h_refunds_85_percent(self):
        self.saturday += timedelta(days=7)
        appt = self.make_booking()
        appt.status = Appointment.Status.CONFIRMED
        appt.occupies_until = None
        appt.save(update_fields=["status", "occupies_until"])
        result = cancel_appointment(appt, by_user=self.user)
        self.assertEqual(result["refund_rate"], Decimal("0.85"))

    def test_cancel_persists_rounded_non_round_refund(self):
        self.saturday += timedelta(days=7)
        appt = self.make_booking()
        appt.status = Appointment.Status.CONFIRMED
        appt.deposit_amount = Decimal("12345")
        appt.occupies_until = None
        appt.save(update_fields=["status", "deposit_amount", "occupies_until"])

        cancel_appointment(appt, by_user=self.user)

        appt.refresh_from_db()
        self.assertEqual(appt.refund_amount, 10493)
        self.assertEqual(appt.refund_rate, Decimal("0.85"))

    def test_cancel_twice_fails(self):
        appt = self.make_booking()
        cancel_appointment(appt, by_user=self.user)
        with self.assertRaises(CancelValidationError):
            cancel_appointment(appt, by_user=self.user)

    def test_cancel_by_other_user_fails(self):
        appt = self.make_booking()
        with self.assertRaises(CancelValidationError):
            cancel_appointment(appt, by_user=self.other_user)

    def test_cancel_expired_hold_fails_and_marks_expired(self):
        appt = self.make_booking()
        appt.occupies_until = timezone.now() - timedelta(minutes=1)
        appt.save(update_fields=["occupies_until"])
        with self.assertRaises(CancelValidationError):
            cancel_appointment(appt, by_user=self.user)
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.EXPIRED)

    # --- تغییر زمان ---

    def test_reschedule_once_succeeds(self):
        appt = self.make_booking()
        new_start = self.saturday + timedelta(hours=1)
        updated = reschedule_appointment(appt, by_user=self.user, new_start_at=new_start)
        self.assertEqual(updated.start_at, new_start)
        self.assertEqual(updated.reschedule_count, 1)

    def test_reschedule_twice_fails(self):
        appt = self.make_booking()
        reschedule_appointment(
            appt, by_user=self.user,
            new_start_at=self.saturday + timedelta(hours=1),
        )
        with self.assertRaises(RescheduleValidationError):
            reschedule_appointment(
                appt, by_user=self.user,
                new_start_at=self.saturday + timedelta(hours=2),
            )

    def test_reschedule_too_close_to_new_start_fails(self):
        appt = self.make_booking()
        fixed_now = timezone.make_aware(
            datetime.combine(self.saturday.date(), time(2, 0)),
            timezone.get_current_timezone(),
        )
        soon = fixed_now.replace(hour=4)
        weekday = (soon.date().weekday() + 2) % 7
        WorkingHour.objects.create(
            provider=self.provider,
            weekday=weekday,
            start_time=soon.time(),
            end_time=(soon + timedelta(minutes=30)).time(),
        )
        with patch(
            "appointments.services.reschedule_booking.timezone.now",
            return_value=fixed_now,
        ):
            free_slots = get_free_slots(
                self.provider,
                self.service,
                soon.date(),
            )
            self.assertIn(soon.time(), free_slots)
            with self.assertRaises(RescheduleValidationError):
                reschedule_appointment(
                    appt,
                    by_user=self.user,
                    new_start_at=soon,
                )

    # --- لاگ و تایم‌لاین ---

    def test_created_log_exists(self):
        appt = self.make_booking()
        self.assertTrue(appt.logs.filter(action="created").exists())

    def test_serializing_expired_hold_does_not_write_to_database(self):
        appointment = self.make_booking()
        appointment.occupies_until = timezone.now() - timedelta(minutes=1)
        appointment.save(update_fields=["occupies_until"])

        data = AppointmentSerializer(appointment).data

        appointment.refresh_from_db()
        self.assertEqual(data["status"], Appointment.Status.HELD)
        self.assertEqual(appointment.status, Appointment.Status.HELD)

    def test_timeline_view_expires_and_logs_expired_hold_explicitly(self):
        appointment = self.make_booking()
        appointment.occupies_until = timezone.now() - timedelta(minutes=1)
        appointment.save(update_fields=["occupies_until"])
        client = APIClient()
        client.force_authenticate(user=self.user)

        response = client.get(
            f"/api/v1/bookings/{appointment.public_id}/timeline/"
        )

        self.assertEqual(response.status_code, 200)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, Appointment.Status.EXPIRED)
        self.assertTrue(
            appointment.logs.filter(action=AppointmentLog.Action.EXPIRED).exists()
        )

    def test_timeline_api_returns_logs(self):
        appt = self.make_booking()
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.get(f"/api/v1/bookings/{appt.public_id}/timeline/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["action"], "created")

    def test_timeline_after_cancel_has_two_logs(self):
        appt = self.make_booking()
        cancel_appointment(appt, by_user=self.user)
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.get(f"/api/v1/bookings/{appt.public_id}/timeline/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(response.data[1]["action"], "cancelled")

    def test_timeline_for_other_user_is_404(self):
        appt = self.make_booking()
        client = APIClient()
        client.force_authenticate(user=self.other_user)
        response = client.get(f"/api/v1/bookings/{appt.public_id}/timeline/")
        self.assertEqual(response.status_code, 404)