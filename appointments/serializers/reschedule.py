from rest_framework import serializers
from django.utils import timezone

from core.validators import validate_not_past, validate_within_31_days


class RescheduleSerializer(serializers.Serializer):
    start_at = serializers.DateTimeField()

    def validate_start_at(self, value):
        local_date = timezone.localtime(value).date()
        validate_not_past(local_date)
        validate_within_31_days(local_date)
        return value
