from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from businesses.permissions import BusinessPermission
from catalog.models import CustomFieldDefinition, Service, ServiceAddon
from catalog.serializers.extras import (
    CustomFieldDefinitionSerializer,
    ServiceAddonSerializer,
)


class ManageExtrasPermission(BusinessPermission):
    required_permission = "extras.manage"


class CustomFieldDefinitionViewSet(ModelViewSet):
    serializer_class = CustomFieldDefinitionSerializer
    permission_classes = [IsAuthenticated, ManageExtrasPermission]

    def get_service(self):
        return get_object_or_404(
            Service,
            pk=self.kwargs["service_pk"],
            business_id=self.kwargs["business_pk"],
        )

    def get_queryset(self):
        return CustomFieldDefinition.objects.filter(
            service_id=self.kwargs["service_pk"],
            service__business_id=self.kwargs["business_pk"],
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["service"] = self.get_service()
        return context

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save(service=self.get_service())
        except IntegrityError as exc:
            raise ValidationError(
                {"key": "فیلدی با این کلید در این خدمت وجود دارد"}
            ) from exc

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError as exc:
            raise ValidationError(
                {"key": "فیلدی با این کلید در این خدمت وجود دارد"}
            ) from exc

    def perform_destroy(self, instance):
        from appointments.models import Appointment
        with transaction.atomic():
            definition = CustomFieldDefinition.objects.select_for_update().get(
                pk=instance.pk
            )
            if Appointment.objects.filter(
                custom_values__has_key=definition.key
            ).exists():
                raise ValidationError(
                    "این فیلد در نوبت‌های قبلی استفاده شده و قابل حذف نیست"
                )
            definition.delete()


class ServiceAddonViewSet(ModelViewSet):
    serializer_class = ServiceAddonSerializer
    permission_classes = [IsAuthenticated, ManageExtrasPermission]

    def get_service(self):
        return get_object_or_404(
            Service,
            pk=self.kwargs["service_pk"],
            business_id=self.kwargs["business_pk"],
        )

    def get_queryset(self):
        return ServiceAddon.objects.filter(
            service_id=self.kwargs["service_pk"],
            service__business_id=self.kwargs["business_pk"],
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["service"] = self.get_service()
        return context

    def perform_create(self, serializer):
        serializer.save(service=self.get_service())

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])