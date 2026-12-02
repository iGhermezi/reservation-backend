from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from catalog.models import TimeOff, WorkingHour


class WorkingHourSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkingHour
        fields = ["id", "weekday", "start_time", "end_time"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        instance = self.instance or WorkingHour()
        for field, value in attrs.items():
            setattr(instance, field, value)
        provider = self.context.get("provider")
        if provider is not None:
            instance.provider = provider
        try:
            instance.full_clean(exclude=["provider"], validate_unique=False)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)
        return attrs


class TimeOffSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeOff
        fields = ["id", "date", "start_time", "end_time"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        instance = self.instance or TimeOff()
        for field, value in attrs.items():
            setattr(instance, field, value)
        provider = self.context.get("provider")
        if provider is not None:
            instance.provider = provider
        try:
            instance.full_clean(exclude=["provider"], validate_unique=False)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)
        return attrs