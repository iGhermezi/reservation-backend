from datetime import datetime, time, timedelta
from types import SimpleNamespace

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient, APIRequestFactory

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business, Membership
from businesses.permissions import BusinessPermission
from catalog.models import Provider, Service, WorkingHour
from catalog.views.provider import ManageProvidersPermission
from catalog.views.service import ManageServicesPermission
from catalog.views.schedule import ManageSchedulePermission


class TenantAuthorizationTests(TestCase):
    def setUp(self):
        self.owner_a = User.objects.create_user(
            "+989120000101",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.owner_b = User.objects.create_user(
            "+989120000102",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business_a = Business.objects.create(
            name="Tenant A", slug="tenant-auth-a", city="Tehran"
        )
        self.business_b = Business.objects.create(
            name="Tenant B", slug="tenant-auth-b", city="Tehran"
        )
        Membership.objects.create(
            user=self.owner_a,
            business=self.business_a,
            role=Membership.Role.OWNER,
        )
        Membership.objects.create(
            user=self.owner_b,
            business=self.business_b,
            role=Membership.Role.OWNER,
        )
        self.provider_a = Provider.objects.create(
            business=self.business_a,
            display_name="Provider A",
        )
        self.provider_b = Provider.objects.create(
            business=self.business_b,
            display_name="Provider B",
        )
        self.service_a = Service.objects.create(
            business=self.business_a,
            name="Service A",
            price=1000,
            duration_minutes=30,
        )
        self.service_b = Service.objects.create(
            business=self.business_b,
            name="Service B",
            price=1000,
            duration_minutes=30,
        )
        self.service_a.providers.add(self.provider_a)
        self.service_b.providers.add(self.provider_b)
        weekday = (timezone.localdate().weekday() + 2) % 7
        self.hour_a = WorkingHour.objects.create(
            provider=self.provider_a,
            weekday=weekday,
            start_time=time(9),
            end_time=time(12),
        )
        self.hour_b = WorkingHour.objects.create(
            provider=self.provider_b,
            weekday=weekday,
            start_time=time(9),
            end_time=time(12),
        )
        self.client = APIClient()
        self.client.force_authenticate(self.owner_a)

    def test_inactive_membership_is_denied_by_business_permission(self):
        membership = Membership.objects.get(
            user=self.owner_a,
            business=self.business_a,
        )
        membership.is_active = False
        membership.save(update_fields=["is_active"])

        response = self.client.get(
            f"/api/v1/businesses/{self.business_a.pk}/services/"
        )

        self.assertEqual(response.status_code, 403)

    def test_required_permission_is_enforced_for_active_staff(self):
        staff = User.objects.create_user(
            "+989120000103",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        Membership.objects.create(
            user=staff,
            business=self.business_a,
            role=Membership.Role.STAFF,
            permissions=[],
        )
        client = APIClient()
        client.force_authenticate(staff)

        paths = [
            f"/api/v1/businesses/{self.business_a.pk}/services/",
            f"/api/v1/businesses/{self.business_a.pk}/providers/",
            f"/api/v1/businesses/{self.business_a.pk}/providers/"
            f"{self.provider_a.pk}/working-hours/",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(client.get(path).status_code, 403)

        self.assertEqual(
            ManageServicesPermission.required_permission,
            "services.manage",
        )
        self.assertEqual(
            ManageProvidersPermission.required_permission,
            "providers.manage",
        )
        self.assertEqual(
            ManageSchedulePermission.required_permission,
            "schedule.manage",
        )

    def test_business_permission_rejects_missing_business_context(self):
        request = APIRequestFactory().get("/api/v1/businesses/")
        request.user = self.owner_a

        allowed = ManageServicesPermission().has_permission(
            request,
            SimpleNamespace(kwargs={}),
        )

        self.assertFalse(allowed)

    def test_business_permission_rejects_object_from_another_tenant(self):
        request = APIRequestFactory().get("/")
        request.user = self.owner_a
        permission = BusinessPermission()

        self.assertFalse(
            permission.has_object_permission(
                request,
                SimpleNamespace(),
                self.provider_b,
            )
        )

    def test_business_permission_rejects_cross_business_object(self):
        request = APIRequestFactory().get("/")
        request.user = self.owner_a
        permission = BusinessPermission()

        allowed = permission.has_object_permission(
            request,
            SimpleNamespace(),
            self.service_b,
        )

        self.assertFalse(allowed)

    def test_service_queryset_hides_other_business_service_id(self):
        response = self.client.get(
            f"/api/v1/businesses/{self.business_a.pk}/services/{self.service_b.pk}/"
        )
        self.assertEqual(response.status_code, 404)

    def test_provider_queryset_hides_other_business_provider_id(self):
        response = self.client.get(
            f"/api/v1/businesses/{self.business_a.pk}/providers/{self.provider_b.pk}/"
        )
        self.assertEqual(response.status_code, 404)

    def test_working_hour_queryset_hides_other_business_hour_id(self):
        response = self.client.get(
            f"/api/v1/businesses/{self.business_a.pk}/providers/"
            f"{self.provider_a.pk}/working-hours/{self.hour_b.pk}/"
        )
        self.assertEqual(response.status_code, 404)

    def test_owner_only_business_endpoint_rejects_active_staff(self):
        staff = User.objects.create_user(
            "+989120000104",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        Membership.objects.create(
            user=staff,
            business=self.business_a,
            role=Membership.Role.STAFF,
            permissions=["services.manage"],
        )
        client = APIClient()
        client.force_authenticate(staff)

        response = client.patch(
            f"/api/v1/businesses/{self.business_a.pk}/",
            {"description": "staff edit"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_cross_business_service_endpoint_is_forbidden(self):
        response = self.client.get(
            f"/api/v1/businesses/{self.business_b.pk}/services/{self.service_b.pk}/"
        )
        self.assertEqual(response.status_code, 403)

    def test_cross_business_provider_endpoint_is_forbidden(self):
        response = self.client.get(
            f"/api/v1/businesses/{self.business_b.pk}/providers/{self.provider_b.pk}/"
        )
        self.assertEqual(response.status_code, 403)

    def test_cross_business_working_hour_endpoint_is_forbidden(self):
        response = self.client.get(
            f"/api/v1/businesses/{self.business_b.pk}/providers/"
            f"{self.provider_b.pk}/working-hours/{self.hour_b.pk}/"
        )
        self.assertEqual(response.status_code, 403)

    def test_cross_business_detail_and_business_endpoints_are_forbidden(self):
        service_response = self.client.get(
            f"/api/v1/businesses/{self.business_b.pk}/services/{self.service_b.pk}/"
        )
        business_response = self.client.patch(
            f"/api/v1/businesses/{self.business_b.pk}/",
            {"description": "cross tenant"},
            format="json",
        )
        self.assertEqual(service_response.status_code, 403)
        self.assertEqual(business_response.status_code, 403)

    def test_other_customer_cannot_read_or_change_appointment(self):
        start = timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=7), time(10))
        )
        appointment = Appointment.objects.create(
            business=self.business_b,
            customer=self.owner_b,
            provider=self.provider_b,
            service=self.service_b,
            start_at=start,
            end_at=start + timedelta(minutes=30),
            duration_minutes=30,
            price_final=1000,
            deposit_amount=0,
            status=Appointment.Status.CONFIRMED,
        )

        timeline = self.client.get(
            f"/api/v1/bookings/{appointment.public_id}/timeline/"
        )
        cancel = self.client.post(
            f"/api/v1/bookings/{appointment.public_id}/cancel/"
        )
        reschedule = self.client.post(
            f"/api/v1/bookings/{appointment.public_id}/reschedule/",
            {"start_at": (start + timedelta(days=1)).isoformat()},
            format="json",
        )

        self.assertEqual(timeline.status_code, 404)
        self.assertEqual(cancel.status_code, 404)
        self.assertEqual(reschedule.status_code, 404)
