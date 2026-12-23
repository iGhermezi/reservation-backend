from datetime import datetime, time, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business
from catalog.models import Provider, Service


class CustomerBookingReadTests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            "+989120000061",
            password="SecurePassword!123",
        )
        self.other_customer = User.objects.create_user(
            "+989120000062",
            password="SecurePassword!123",
        )
        self.business = Business.objects.create(
            name="Booking read clinic",
            slug="booking-read-clinic",
            city="Kerman",
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Booking provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Booking service",
            price=500000,
            duration_minutes=20,
            deposit_amount=100000,
        )
        self.service.providers.add(self.provider)

    def create_appointment(self, customer, start_at):
        return Appointment.objects.create(
            business=self.business,
            customer=customer,
            provider=self.provider,
            service=self.service,
            start_at=start_at,
            end_at=start_at + timedelta(minutes=20),
            duration_minutes=20,
            price_final=500000,
            deposit_amount=100000,
            status=Appointment.Status.CONFIRMED,
            occupies_until=None,
        )

    def test_booking_list_requires_authentication(self):
        response = self.client.get("/api/v1/bookings/mine/")

        self.assertEqual(response.status_code, 401)

    def test_booking_list_returns_only_own_appointments_in_descending_order(self):
        now = timezone.now()
        older = self.create_appointment(
            self.customer,
            now + timedelta(days=2),
        )
        newer = self.create_appointment(
            self.customer,
            now + timedelta(days=4),
        )
        self.create_appointment(
            self.other_customer,
            now + timedelta(days=5),
        )
        self.client.force_authenticate(self.customer)

        response = self.client.get("/api/v1/bookings/mine/")

        self.assertEqual(response.status_code, 200)
        results = response.data["results"]
        self.assertEqual(
            [item["public_id"] for item in results],
            [str(newer.public_id), str(older.public_id)],
        )
        self.assertEqual(results[0]["business_name"], self.business.name)
        self.assertEqual(results[0]["service_name"], self.service.name)
        self.assertEqual(
            results[0]["provider_display_name"],
            self.provider.display_name,
        )
        self.assertEqual(results[0]["price_final"], "500000")

    def test_customer_can_read_own_booking_detail(self):
        appointment = self.create_appointment(
            self.customer,
            timezone.make_aware(
                datetime.combine(
                    timezone.localdate() + timedelta(days=2),
                    time(10),
                ),
                timezone.get_current_timezone(),
            ),
        )
        self.client.force_authenticate(self.customer)

        response = self.client.get(
            f"/api/v1/bookings/{appointment.public_id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["public_id"], str(appointment.public_id))

    def test_another_customer_gets_not_found_for_booking_detail(self):
        appointment = self.create_appointment(
            self.customer,
            timezone.now() + timedelta(days=2),
        )
        self.client.force_authenticate(self.other_customer)

        response = self.client.get(
            f"/api/v1/bookings/{appointment.public_id}/"
        )

        self.assertEqual(response.status_code, 404)
