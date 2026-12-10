from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from appointments.models import AppointmentLog


class AppointmentLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = AppointmentLog
        fields = ["action", "note", "actor_name", "created_at"]

    @extend_schema_field(OpenApiTypes.STR)
    def get_actor_name(self, obj):
        if obj.actor is None:
            return None
        return obj.actor.get_full_name()
