from datetime import datetime, time, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business, Membership, PERMISSIONS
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


class BusinessBookingListTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("+989120001001", password="x")
        self.staff_with_permission = User.objects.create_user(
            "+989120001002",
            password="x",
        )
        self.staff_without_permission = User.objects.create_user(
            "+989120001003",
            password="x",
        )
        self.other_member = User.objects.create_user("+989120001004", password="x")
        self.customer = User.objects.create_user("+989120001005", password="x")
        self.business = Business.objects.create(
            name="Panel clinic",
            slug="panel-clinic",
            city="Kerman",
        )
        self.other_business = Business.objects.create(
            name="Other clinic",
            slug="other-clinic",
            city="Tehran",
        )
        Membership.objects.create(
            user=self.owner,
            business=self.business,
            role=Membership.Role.OWNER,
            permissions=list(PERMISSIONS),
        )
        Membership.objects.create(
            user=self.staff_with_permission,
            business=self.business,
            role=Membership.Role.STAFF,
            permissions=["appointments.view"],
        )
        Membership.objects.create(
            user=self.staff_without_permission,
            business=self.business,
            role=Membership.Role.STAFF,
            permissions=[],
        )
        Membership.objects.create(
            user=self.other_member,
            business=self.other_business,
            role=Membership.Role.STAFF,
            permissions=["appointments.view"],
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Panel provider",
        )
        self.other_provider = Provider.objects.create(
            business=self.other_business,
            display_name="Other provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Panel service",
            price=500000,
            duration_minutes=20,
            deposit_amount=100000,
        )
        self.other_service = Service.objects.create(
            business=self.other_business,
            name="Other service",
            price=500000,
            duration_minutes=20,
            deposit_amount=100000,
        )
        tz = timezone.get_current_timezone()
        self.first_start = timezone.make_aware(
            datetime(2026, 1, 10, 9, 0),
            tz,
        )
        self.second_start = timezone.make_aware(
            datetime(2026, 1, 11, 10, 0),
            tz,
        )
        self.first = self.create_booking(
            self.business,
            self.provider,
            self.service,
            self.first_start,
            Appointment.Status.CONFIRMED,
        )
        self.second = self.create_booking(
            self.business,
            self.provider,
            self.service,
            self.second_start,
            Appointment.Status.CANCELLED,
        )
        self.other = self.create_booking(
            self.other_business,
            self.other_provider,
            self.other_service,
            self.second_start,
            Appointment.Status.CONFIRMED,
        )

    def create_booking(self, business, provider, service, start_at, status):
        return Appointment.objects.create(
            business=business,
            customer=self.customer,
            provider=provider,
            service=service,
            start_at=start_at,
            end_at=start_at + timedelta(minutes=20),
            duration_minutes=20,
            price_final=500000,
            deposit_amount=100000,
            status=status,
            name_snapshot="Snapshot Name",
            phone_snapshot="09120000000",
            custom_values={"symptom": "test"},
        )

    def url(self):
        return f"/api/v1/businesses/{self.business.pk}/bookings/"

    def test_owner_and_staff_with_permission_see_business_bookings(self):
        for user in (self.owner, self.staff_with_permission):
            with self.subTest(user=user.phone_number):
                self.client.force_authenticate(user)
                response = self.client.get(self.url())
                self.assertEqual(response.status_code, 200)
                ids = [item["public_id"] for item in response.data["results"]]
                self.assertEqual(ids, [str(self.first.public_id), str(self.second.public_id)])
                self.assertEqual(response.data["results"][0]["customer_name"], "Snapshot Name")

    def test_anonymous_member_and_permission_authorization(self):
        self.client.force_authenticate(None)
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 401)

        self.client.force_authenticate(self.staff_without_permission)
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 403)

        self.client.force_authenticate(self.other_member)
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 403)

    def test_status_and_date_filters(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url(), {"status": "confirmed"})
        self.assertEqual(
            [item["public_id"] for item in response.data["results"]],
            [str(self.first.public_id)],
        )

        response = self.client.get(
            self.url(),
            {"date_from": "2026-01-11", "date_to": "2026-01-11"},
        )
        self.assertEqual(
            [item["public_id"] for item in response.data["results"]],
            [str(self.second.public_id)],
        )

    def test_provider_filter_and_other_business_never_leaks(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(
            self.url(),
            {"provider": self.provider.pk},
        )
        ids = [item["public_id"] for item in response.data["results"]]
        self.assertEqual(ids, [str(self.first.public_id), str(self.second.public_id)])
        self.assertNotIn(str(self.other.public_id), ids)
