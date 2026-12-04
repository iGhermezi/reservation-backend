from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from appointments.models import Appointment
from businesses.models import Business
from businesses.permissions import BusinessPermission
from catalog.models import Provider
from catalog.serializers.provider import ProviderSerializer


class ManageProvidersPermission(BusinessPermission):
    required_permission = "providers.manage"


class ProviderViewSet(ModelViewSet):
    serializer_class = ProviderSerializer
    permission_classes = [IsAuthenticated, ManageProvidersPermission]

    def get_business(self):
        return get_object_or_404(Business, pk=self.kwargs["business_pk"])

    def get_queryset(self):
        return Provider.objects.filter(business_id=self.kwargs["business_pk"])

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["business"] = self.get_business()
        return context

    def perform_create(self, serializer):
        serializer.save(business=self.get_business())

    def _active_appointments(self, provider):
        now = timezone.now()
        return Appointment.objects.filter(
            provider=provider,
            status__in=[
                Appointment.Status.HELD,
                Appointment.Status.PENDING_REVIEW,
                Appointment.Status.AWAITING_REUPLOAD,
                Appointment.Status.CONFIRMED,
            ],
            end_at__gt=now,
        ).exclude(
            status=Appointment.Status.HELD,
            occupies_until__lt=now,
        )

    def _deactivate(self, provider):
        with transaction.atomic():
            locked = Provider.objects.select_for_update().get(pk=provider.pk)
            if self._active_appointments(locked).exists():
                raise ValidationError(
                    "ارائه‌دهنده دارای نوبت فعال است و فعلاً قابل غیرفعال‌سازی نیست"
                )
            locked.services.clear()
            locked.is_active = False
            locked.save(update_fields=["is_active", "updated_at"])

    def perform_update(self, serializer):
        if serializer.validated_data.get("is_active") is False:
            with transaction.atomic():
                locked = Provider.objects.select_for_update().get(
                    pk=serializer.instance.pk
                )
                if self._active_appointments(locked).exists():
                    raise ValidationError(
                        "ارائه‌دهنده دارای نوبت فعال است و فعلاً قابل غیرفعال‌سازی نیست"
                    )
                serializer.save()
                locked.services.clear()
                locked.is_active = False
                locked.save(update_fields=["is_active", "updated_at"])
            return
        serializer.save()

    def perform_destroy(self, instance):
        self._deactivate(instance)