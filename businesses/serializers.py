from rest_framework import serializers
from catalog.models import CustomFieldDefinition, Provider, Service, ServiceAddon
from businesses.models import Business


class PublicBusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = ["id", "name", "slug", "description", "city"]


class PublicCustomFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomFieldDefinition
        fields = [
            "id",
            "key",
            "label",
            "field_type",
            "is_required",
            "choices",
            "unit_price",
        ]


class PublicServiceAddonSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceAddon
        fields = ["id", "name", "price"]


class PublicServiceSerializer(serializers.ModelSerializer):
    provider_ids = serializers.SerializerMethodField()
    custom_fields = PublicCustomFieldSerializer(many=True, read_only=True)
    addons = PublicServiceAddonSerializer(
        source="active_addons",
        many=True,
        read_only=True,
    )

    class Meta:
        model = Service
        fields = [
            "id",
            "name",
            "description",
            "price",
            "duration_type",
            "duration_minutes",
            "min_minutes",
            "max_minutes",
            "step_minutes",
            "deposit_amount",
            "capacity",
            "provider_ids",
            "custom_fields",
            "addons",
        ]

    def get_provider_ids(self, service):
        return [provider.pk for provider in service.active_providers]


class PublicProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Provider
        fields = ["id", "display_name", "specialty"]


class PublicBusinessPageSerializer(serializers.Serializer):
    business = PublicBusinessSerializer()
    services = PublicServiceSerializer(many=True)
    providers = PublicProviderSerializer(many=True)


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