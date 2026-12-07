from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from appointments.services.active_appointments import active_appointments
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
        return active_appointments(provider=provider)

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
        with transaction.atomic():
            try:
                locked = Provider.objects.select_for_update().get(
                    pk=serializer.instance.pk
                )
            except Provider.DoesNotExist as exc:
                raise Http404 from exc
            locked.refresh_from_db()
            serializer.instance = locked
            if serializer.validated_data.get("is_active") is False:
                if self._active_appointments(locked).exists():
                    raise ValidationError(
                        "ارائه‌دهنده دارای نوبت فعال است و فعلاً قابل غیرفعال‌سازی نیست"
                    )
                serializer.save()
                locked.services.clear()
            else:
                serializer.save()

    def perform_destroy(self, instance):
        try:
            self._deactivate(instance)
        except Provider.DoesNotExist as exc:
            raise Http404 from exc