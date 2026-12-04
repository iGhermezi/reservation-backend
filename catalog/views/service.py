from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from businesses.models import Business
from businesses.permissions import BusinessPermission
from catalog.models import Service
from catalog.serializers.service import ServiceSerializer


class ManageServicesPermission(BusinessPermission):
    required_permission = "services.manage"


class ServiceViewSet(ModelViewSet):
    serializer_class = ServiceSerializer
    permission_classes = [IsAuthenticated, ManageServicesPermission]

    def get_business(self):
        return get_object_or_404(Business, pk=self.kwargs["business_pk"])

    def get_queryset(self):
        return Service.objects.filter(
            business_id=self.kwargs["business_pk"]
        ).prefetch_related("providers")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["business"] = self.get_business()
        return context

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save(business=self.get_business())
        except IntegrityError as exc:
            raise ValidationError(
                {"name": "خدمتی با این نام در این کسب‌وکار وجود دارد"}
            ) from exc

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError as exc:
            raise ValidationError(
                {"name": "خدمتی با این نام در این کسب‌وکار وجود دارد"}
            ) from exc

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])