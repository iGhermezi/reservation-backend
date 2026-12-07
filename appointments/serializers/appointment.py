from rest_framework import serializers

from appointments.models import Appointment
from appointments.models import AppointmentLog
from django.utils import timezone
from appointments.services.log import log_appointment


class AppointmentSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        if (
            instance.status == Appointment.Status.HELD
            and (
                instance.occupies_until is None
                or instance.occupies_until <= timezone.now()
            )
        ):
            instance.status = Appointment.Status.EXPIRED
            instance.status_reason = "مهلت نگهداری نوبت به پایان رسید"
            instance.save(update_fields=["status", "status_reason", "updated_at"])
            log_appointment(
                instance,
                AppointmentLog.Action.EXPIRED,
                actor=None,
                note="نوبت نگهداری به صورت خودکار منقضی شد",
            )
        return super().to_representation(instance)
    class Meta:
        model = Appointment
        fields = [
            "public_id",
            "business",
            "customer",
            "provider",
            "service",
            "start_at",
            "end_at",
            "duration_minutes",
            "price_final",
            "deposit_amount",
            "status",
            "occupies_until",
            "review_deadline_at",
            "status_reason",
            "created_via",
            "custom_values",
        ]
        read_only_fields = [
            "public_id",
            "business",
            "customer",
            "provider",
            "service",
            "start_at",
            "end_at",
            "duration_minutes",
            "price_final",
            "deposit_amount",
            "status",
            "occupies_until",
            "review_deadline_at",
            "status_reason",
            "created_via",
            "custom_values",
        ]
