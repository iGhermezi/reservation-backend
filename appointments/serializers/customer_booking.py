from rest_framework import serializers

from appointments.models import Appointment


class CustomerBookingSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source="business.name", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)
    provider_display_name = serializers.CharField(
        source="provider.display_name",
        read_only=True,
    )

    class Meta:
        model = Appointment
        fields = [
            "public_id",
            "business_name",
            "service_name",
            "provider_display_name",
            "status",
            "start_at",
            "end_at",
            "duration_minutes",
            "price_final",
            "deposit_amount",
            "refund_amount",
            "refund_rate",
            "created_at",
        ]
