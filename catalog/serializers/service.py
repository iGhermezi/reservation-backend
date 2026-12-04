from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from catalog.models import Provider, Service


class ServiceSerializer(serializers.ModelSerializer):
    providers = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Provider.objects.all(), required=False
    )

    class Meta:
        model = Service
        fields = [
            "id", "name", "description", "price",
            "duration_type", "duration_minutes",
            "min_minutes", "max_minutes", "step_minutes",
            "deposit_amount", "capacity", "providers", "is_active",
        ]
        read_only_fields = ["id"]

    def validate_providers(self, value):
        business = self.context.get("business")
        if business is not None:
            for provider in value:
                if provider.business_id != business.id:
                    raise serializers.ValidationError(
                        "ارائه‌دهنده باید متعلق به همین کسب‌وکار باشد"
                    )
        return value

    def validate(self, attrs):
        instance = self.instance or Service()
        for field, value in attrs.items():
            if field == "providers":
                continue
            setattr(instance, field, value)
        business = self.context.get("business")
        if business is not None:
            instance.business = business
        name = attrs.get("name", getattr(instance, "name", None))
        if name and business is not None:
            exists = Service.objects.filter(
                business=business, name=name, is_active=True
            ).exclude(pk=instance.pk or 0).exists()
            if exists:
                raise serializers.ValidationError(
                    {"name": "خدمتی با این نام در این کسب‌وکار وجود دارد"}
                )
        try:
            instance.full_clean(exclude=["providers"], validate_unique=False)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)
        return attrs