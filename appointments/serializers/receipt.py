from django.urls import reverse
from rest_framework import serializers

from appointments.models import Receipt
from appointments.validators import validate_receipt_image


class ReceiptUploadSerializer(serializers.Serializer):
    file = serializers.ImageField()

    def validate_file(self, value):
        validate_receipt_image(value)
        return value


class ReceiptReviewSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False)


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
        ]
        read_only_fields = fields

    def get_image_url(self, receipt):
        url = reverse("receipt-image", kwargs={"receipt_pk": receipt.pk})
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request else url
