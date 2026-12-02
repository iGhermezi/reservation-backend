from rest_framework import serializers

from businesses.models import Business


class BusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = ["id", "name", "slug", "description", "city", "is_active"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        if self.instance is not None and "slug" in attrs:
            if attrs["slug"] != self.instance.slug:
                raise serializers.ValidationError(
                    {"slug": "slug قابل تغییر نیست"}
                )
        return attrs