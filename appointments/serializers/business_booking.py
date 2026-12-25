from rest_framework import serializers

from appointments.models import Appointment


class BusinessBookingSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="name_snapshot", read_only=True)
    customer_phone = serializers.CharField(source="phone_snapshot", read_only=True)
    service_id = serializers.IntegerField(source="service.id", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)
    provider_id = serializers.IntegerField(source="provider.id", read_only=True)
    provider_display_name = serializers.CharField(
        source="provider.display_name",
        read_only=True,
    )

    class Meta:
        model = Appointment
        fields = [
            "public_id",
            "status",
            "start_at",
            "end_at",
            "duration_minutes",
            "customer_name",
            "customer_phone",
            "service_id",
            "service_name",
            "provider_id",
            "provider_display_name",
            "price_final",
            "deposit_amount",
            "refund_amount",
            "refund_rate",
            "custom_values",
            "created_at",
        ]
