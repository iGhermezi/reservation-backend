from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business
from catalog.models import Provider
from catalog.serializers.service import ServiceSerializer
from catalog.tests.test_helpers import CatalogGuardTestMixin
from catalog.views.provider import ProviderViewSet


class ProviderGuardTests(CatalogGuardTestMixin, TestCase):
    def test_inactive_provider_cannot_be_assigned_to_service(self):
        inactive_provider = Provider.objects.create(
            business=self.business,
            display_name="Inactive provider",
            is_active=False,
        )
        serializer = ServiceSerializer(
            context={"business": self.business}
        )
        with self.assertRaises(serializers.ValidationError):
            serializer.validate_providers([inactive_provider])

    def test_active_provider_from_other_business_cannot_be_assigned(self):
        other_business = Business.objects.create(
            name="Other business",
            slug="other-catalog-guard-test",
            city="Tehran",
        )
        provider = Provider.objects.create(
            business=other_business,
            display_name="Other provider",
        )
        serializer = ServiceSerializer(context={"business": self.business})

        with self.assertRaises(serializers.ValidationError):
            serializer.validate_providers([provider])

    def test_provider_with_active_appointments_cannot_be_deactivated(self):
        self.make_appointment()

        with self.assertRaises(ValidationError):
            ProviderViewSet().perform_destroy(self.provider)

        self.provider.refresh_from_db()
        self.assertTrue(self.provider.is_active)
        self.assertTrue(self.service.providers.filter(pk=self.provider.pk).exists())

    def test_delete_provider_with_active_appointment_is_rejected(self):
        self.make_appointment()
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/{self.provider.pk}/"
        )

        self.assertEqual(response.status_code, 400)
        self.provider.refresh_from_db()
        self.assertTrue(self.provider.is_active)

    def test_patch_provider_deactivation_with_active_appointment_is_rejected(self):
        self.make_appointment()
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.patch(
            f"/api/v1/businesses/{self.business.pk}/providers/{self.provider.pk}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.provider.refresh_from_db()
        self.assertTrue(self.provider.is_active)

    def test_delete_provider_without_active_appointments_succeeds_and_clears_links(self):
        self.make_appointment(status=Appointment.Status.CANCELLED)
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/{self.provider.pk}/"
        )

        self.assertEqual(response.status_code, 204)
        self.provider.refresh_from_db()
        self.assertFalse(self.provider.is_active)
        self.assertFalse(self.service.providers.filter(pk=self.provider.pk).exists())

    def test_patch_provider_without_active_appointments_succeeds_and_clears_links(self):
        self.make_appointment(
            day=timezone.localdate() - timedelta(days=7),
        )
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.patch(
            f"/api/v1/businesses/{self.business.pk}/providers/{self.provider.pk}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.provider.refresh_from_db()
        self.assertFalse(self.provider.is_active)
        self.assertFalse(self.service.providers.filter(pk=self.provider.pk).exists())
