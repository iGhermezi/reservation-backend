from rest_framework import serializers

from catalog.models import CustomFieldDefinition, ServiceAddon


class CustomFieldDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomFieldDefinition
        fields = ["id", "key", "label", "field_type", "is_required", "choices", "unit_price"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        field_type = attrs.get("field_type", getattr(self.instance, "field_type", None))
        choices = attrs.get("choices", getattr(self.instance, "choices", None))
        if field_type == "choice" and not choices:
            raise serializers.ValidationError(
                {"choices": "فیلد از نوع انتخاب باید حداقل یک گزینه داشته باشد"}
            )
        service = self.context.get("service")
        key = attrs.get("key", getattr(self.instance, "key", None))
        if key and service is not None:
            exists = CustomFieldDefinition.objects.filter(
                service=service, key=key
            ).exclude(pk=self.instance.pk if self.instance else 0).exists()
            if exists:
                raise serializers.ValidationError(
                    {"key": "فیلدی با این کلید در این خدمت وجود دارد"}
                )
        return attrs


class ServiceAddonSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceAddon
        fields = ["id", "name", "price", "is_active"]
        read_only_fields = ["id"]