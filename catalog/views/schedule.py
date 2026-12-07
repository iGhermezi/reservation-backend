from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from businesses.permissions import BusinessPermission
from catalog.models import Provider, TimeOff, WorkingHour
from catalog.serializers.working_hour import (
    TimeOffSerializer,
    WorkingHourSerializer,
    has_active_appointment_in_working_hour,
)


class ManageSchedulePermission(BusinessPermission):
    required_permission = "schedule.manage"


class WorkingHourViewSet(ModelViewSet):
    serializer_class = WorkingHourSerializer
    permission_classes = [IsAuthenticated, ManageSchedulePermission]

    def get_provider(self):
        return get_object_or_404(
            Provider,
            pk=self.kwargs["provider_pk"],
            business_id=self.kwargs["business_pk"],
        )

    def get_queryset(self):
        return WorkingHour.objects.filter(
            provider_id=self.kwargs["provider_pk"],
            provider__business_id=self.kwargs["business_pk"],
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["provider"] = self.get_provider()
        return context

    def perform_create(self, serializer):
        serializer.save(provider=self.get_provider())

    def perform_destroy(self, instance):
        with transaction.atomic():
            try:
                provider = Provider.objects.select_for_update().get(
                    pk=instance.provider_id
                )
            except Provider.DoesNotExist as exc:
                raise Http404 from exc
            if has_active_appointment_in_working_hour(instance, provider):
                raise ValidationError(
                    "برای این ساعت کاری نوبت فعال ثبت شده است"
                )
            instance.delete()


class TimeOffViewSet(ModelViewSet):
    serializer_class = TimeOffSerializer
    permission_classes = [IsAuthenticated, ManageSchedulePermission]

    def get_provider(self):
        return get_object_or_404(
            Provider,
            pk=self.kwargs["provider_pk"],
            business_id=self.kwargs["business_pk"],
        )

    def get_queryset(self):
        return TimeOff.objects.filter(
            provider_id=self.kwargs["provider_pk"],
            provider__business_id=self.kwargs["business_pk"],
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["provider"] = self.get_provider()
        return context

    def perform_create(self, serializer):
        serializer.save(provider=self.get_provider())