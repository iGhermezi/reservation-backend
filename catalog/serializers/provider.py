from rest_framework import serializers

from catalog.models import Provider


class ProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Provider
        fields = ["id", "display_name", "specialty", "user", "is_active"]
        read_only_fields = ["id"]