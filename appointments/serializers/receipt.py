from django.urls import reverse
from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from appointments.models import Receipt
from appointments.validators import validate_receipt_image


class ReceiptUploadSerializer(serializers.Serializer):
    file = serializers.ImageField()

    def validate_file(self, value):
        validate_receipt_image(value)
        return value


class ReceiptReviewSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False)


class ReceiptApprovalSerializer(serializers.Serializer):
    verified_amount = serializers.IntegerField(
        min_value=1,
        max_value=9223372036854775807,
    )

    def validate_verified_amount(self, value):
        if isinstance(self.initial_data.get("verified_amount"), bool):
            raise serializers.ValidationError(
                "A positive integer is required."
            )
        appointment = self.context.get("appointment")
        if appointment is not None and value < appointment.deposit_amount:
            raise serializers.ValidationError(
                "The verified amount cannot be less than the appointment deposit."
            )
        return value


class ReceiptSerializer(serializers.ModelSerializer):
    appointment = serializers.UUIDField(
        source="appointment.public_id",
        read_only=True,
    )
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Receipt
        fields = [
            "id",
            "appointment",
            "uploader",
            "image_url",
            "status",
            "uploaded_at",
            "reviewed_at",
            "reviewer",
            "rejection_reason",
            "verified_amount",
        ]
        read_only_fields = fields

    @extend_schema_field(OpenApiTypes.URI)
    def get_image_url(self, receipt):
        url = reverse("receipt-image", kwargs={"receipt_pk": receipt.pk})
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request else url
