from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.db import close_old_connections
from django.db import IntegrityError, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business
from catalog.models import Provider
from catalog.serializers.provider import ProviderSerializer
from catalog.serializers.service import ServiceSerializer
from catalog.tests.test_helpers import CatalogGuardTestMixin
from catalog.views.provider import ProviderViewSet


class ProviderGuardTests(CatalogGuardTestMixin, TestCase):
    def test_inactive_provider_rechecked_when_service_is_saved(self):
        serializer = ServiceSerializer(
            self.service,
            data={"providers": [self.provider.pk]},
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        Provider.objects.filter(pk=self.provider.pk).update(is_active=False)

        with self.assertRaises(ValidationError):
            serializer.save()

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
        serializer = ServiceSerializer(
            self.service,
            data={"providers": [provider.pk]},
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

    def test_provider_deactivation_allowed_with_expired_held_appointment(self):
        appointment = self.make_appointment(status=Appointment.Status.HELD)
        appointment.occupies_until = timezone.now() - timedelta(minutes=1)
        appointment.save(update_fields=["occupies_until"])
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/{self.provider.pk}/"
        )

        self.assertEqual(response.status_code, 204)
        self.provider.refresh_from_db()
        self.assertFalse(self.provider.is_active)
        self.assertFalse(self.service.providers.filter(pk=self.provider.pk).exists())

    def test_provider_deactivation_rejected_with_active_held_appointment(self):
        self.make_appointment(status=Appointment.Status.HELD)
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/{self.provider.pk}/"
        )

        self.assertEqual(response.status_code, 400)
        self.provider.refresh_from_db()
        self.assertTrue(self.provider.is_active)

    def test_provider_deactivation_cannot_have_held_appointment_without_expiry(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_appointment(
                    status=Appointment.Status.HELD,
                    hold_expiry=False,
                )

    def test_provider_deactivation_allowed_with_no_appointments(self):
        client = APIClient()
        client.force_authenticate(self.user)

        response = client.delete(
            f"/api/v1/businesses/{self.business.pk}/providers/{self.provider.pk}/"
        )

        self.assertEqual(response.status_code, 204)
        self.provider.refresh_from_db()
        self.assertFalse(self.provider.is_active)
        self.assertFalse(self.service.providers.filter(pk=self.provider.pk).exists())

    def test_provider_deactivation_allowed_with_terminal_appointments(self):
        for index, status in enumerate(
            [
                Appointment.Status.EXPIRED,
                Appointment.Status.COMPLETED,
                Appointment.Status.NO_SHOW,
            ],
            start=1,
        ):
            with self.subTest(status=status):
                provider = Provider.objects.create(
                    business=self.business,
                    display_name=f"Terminal appointment provider {index}",
                )
                self.service.providers.add(provider)
                self.make_appointment(provider=provider, status=status)
                client = APIClient()
                client.force_authenticate(self.user)

                response = client.delete(
                    f"/api/v1/businesses/{self.business.pk}/providers/{provider.pk}/"
                )

                self.assertEqual(response.status_code, 204)
                provider.refresh_from_db()
                self.assertFalse(provider.is_active)
                self.assertFalse(
                    self.service.providers.filter(pk=provider.pk).exists()
                )


class ProviderUpdateConcurrencyTests(CatalogGuardTestMixin, TransactionTestCase):
    def test_concurrent_independent_provider_updates_survive(self):
        barrier = Barrier(2)
        stale_display_name = Provider.objects.get(pk=self.provider.pk)
        stale_specialty = Provider.objects.get(pk=self.provider.pk)
        display_serializer = ProviderSerializer(
            stale_display_name,
            data={"display_name": "Updated provider"},
            partial=True,
            context={"business": self.business},
        )
        specialty_serializer = ProviderSerializer(
            stale_specialty,
            data={"specialty": "Updated specialty"},
            partial=True,
            context={"business": self.business},
        )
        self.assertTrue(display_serializer.is_valid(), display_serializer.errors)
        self.assertTrue(specialty_serializer.is_valid(), specialty_serializer.errors)
        view = ProviderViewSet()

        def update(serializer):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                view.perform_update(serializer)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(update, display_serializer),
                executor.submit(update, specialty_serializer),
            ]
            for future in futures:
                future.result(timeout=30)

        self.provider.refresh_from_db()
        self.assertEqual(self.provider.display_name, "Updated provider")
        self.assertEqual(self.provider.specialty, "Updated specialty")
