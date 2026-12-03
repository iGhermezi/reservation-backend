from rest_framework import serializers

from businesses.models import Membership
from catalog.models import Provider


class ProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Provider
        fields = ["id", "display_name", "specialty", "user", "is_active"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        user = attrs.get("user", getattr(self.instance, "user", None))
        if user is None:
            return attrs

        business = self.context.get("business")
        if business is None or not Membership.objects.filter(
            user=user,
            business=business,
            is_active=True,
        ).exists():
            raise serializers.ValidationError(
                {"user": "کاربر باید عضو فعال این کسب‌وکار باشد"}
            )
        return attrs