import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import EmailValidator, URLValidator
from rest_framework import serializers

from businesses.models import Business, BusinessImage
from businesses.validators import MAX_BUSINESS_IMAGE_SIZE_BYTES
from catalog.models import CustomFieldDefinition, Provider, Service, ServiceAddon
from drf_spectacular.utils import extend_schema_field


class PublicBusinessSerializer(serializers.ModelSerializer):
    banner = serializers.ImageField(read_only=True, allow_null=True)
    avatar = serializers.ImageField(read_only=True, allow_null=True)
    owner_photo = serializers.SerializerMethodField()
    gallery_images = serializers.SerializerMethodField()
    owner_profile = serializers.SerializerMethodField()
    contacts = serializers.SerializerMethodField()

    class Meta:
        model = Business
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "category",
            "category_other",
            "theme_color",
            "short_description",
            "province",
            "city",
            "service_mode",
            "address",
            "latitude",
            "longitude",
            "banner",
            "avatar",
            "gallery_images",
            "contacts",
            "owner_profile",
            "owner_photo",
        ]

    @extend_schema_field(serializers.ListField(child=serializers.URLField()))
    def get_gallery_images(self, business):
        request = self.context.get("request")
        urls = []
        for gallery_image in business.gallery_images.all():
            url = gallery_image.image.url
            urls.append(request.build_absolute_uri(url) if request else url)
        return urls

    @extend_schema_field(serializers.DictField(child=serializers.CharField()))
    def get_contacts(self, business):
        return {
            key: value
            for key, value in business.contacts.items()
            if isinstance(value, str) and value.strip()
        }

    @extend_schema_field(serializers.DictField(child=serializers.CharField()))
    def get_owner_profile(self, business):
        allowed_keys = {
            "name",
            "bio",
            "edu",
            "exp",
            "license",
            "phone",
            "email",
        }
        return {
            key: details["v"]
            for key, details in business.owner_profile.items()
            if key in allowed_keys
            and isinstance(details, dict)
            and details.get("on") is True
            and isinstance(details.get("v"), str)
            and details["v"].strip()
        }

    @extend_schema_field(serializers.URLField(allow_null=True))
    def get_owner_photo(self, business):
        if not business.owner_photo_visible or not business.owner_photo:
            return None
        url = business.owner_photo.url
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request else url

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.service_mode == Business.ServiceMode.REMOTE:
            data.pop("address")
            data.pop("latitude")
            data.pop("longitude")
        if not instance.owner_photo_visible:
            data.pop("owner_photo")
        return data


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

    @extend_schema_field(serializers.ListField(child=serializers.IntegerField()))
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


class BusinessCategorySerializer(serializers.Serializer):
    id = serializers.CharField()
    label = serializers.CharField()
    suggestions = serializers.ListField(child=serializers.CharField())


class BusinessImageSerializer(serializers.ModelSerializer):
    image = serializers.ImageField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = BusinessImage
        fields = ["id", "image", "image_url", "sort_order"]
        read_only_fields = ["id", "image_url"]

    @extend_schema_field(serializers.URLField())
    def get_image_url(self, instance):
        request = self.context.get("request")
        url = instance.image.url
        return request.build_absolute_uri(url) if request else url

    def validate_image(self, value):
        if value.size > MAX_BUSINESS_IMAGE_SIZE_BYTES:
            raise serializers.ValidationError(
                "Business images must be no larger than 5 MB."
            )
        return value


class BusinessSerializer(serializers.ModelSerializer):
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=1500,
    )
    category_other = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
    )
    short_description = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=120,
    )
    latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
    )
    longitude = serializers.DecimalField(
        max_digits=10,
        decimal_places=6,
        required=False,
        allow_null=True,
    )
    contacts = serializers.JSONField(required=False)
    owner_profile = serializers.JSONField(required=False)
    banner = serializers.ImageField(required=False, allow_null=True)
    avatar = serializers.ImageField(required=False, allow_null=True)
    owner_photo = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Business
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "city",
            "is_active",
            "category",
            "category_other",
            "theme_color",
            "short_description",
            "province",
            "address",
            "latitude",
            "longitude",
            "service_mode",
            "contacts",
            "owner_profile",
            "banner",
            "avatar",
            "owner_photo",
            "owner_photo_visible",
        ]
        read_only_fields = ["id"]

    def validate_theme_color(self, value):
        if re.fullmatch(r"#[0-9a-fA-F]{6}", value) is None:
            raise serializers.ValidationError(
                "Use a six-digit hexadecimal color such as #e8b04b."
            )
        return value

    def validate_contacts(self, value):
        allowed_keys = {
            "phone",
            "whatsapp",
            "telegram",
            "instagram",
            "website",
            "email",
        }
        if not isinstance(value, dict):
            raise serializers.ValidationError("Contacts must be an object.")
        unknown_keys = set(value) - allowed_keys
        if unknown_keys:
            raise serializers.ValidationError(
                {"unknown": sorted(unknown_keys)}
            )
        for key, contact in value.items():
            if not isinstance(contact, str):
                raise serializers.ValidationError(
                    {key: "Contact values must be strings."}
                )
            if key == "email" and contact:
                try:
                    EmailValidator()(contact)
                except DjangoValidationError as exc:
                    raise serializers.ValidationError({key: exc.messages}) from exc
            if key == "website" and contact:
                try:
                    URLValidator()(contact)
                except DjangoValidationError as exc:
                    raise serializers.ValidationError({key: exc.messages}) from exc
        return value

    def validate_owner_profile(self, value):
        allowed_keys = {
            "name",
            "bio",
            "edu",
            "exp",
            "license",
            "phone",
            "email",
        }
        if not isinstance(value, dict):
            raise serializers.ValidationError("Owner profile must be an object.")
        unknown_keys = set(value) - allowed_keys
        if unknown_keys:
            raise serializers.ValidationError(
                {"unknown": sorted(unknown_keys)}
            )
        for key, details in value.items():
            if (
                not isinstance(details, dict)
                or set(details) != {"on", "v"}
                or not isinstance(details["on"], bool)
                or not isinstance(details["v"], str)
            ):
                raise serializers.ValidationError(
                    {key: 'Each entry must contain exactly {"on": bool, "v": str}.'}
                )
            if key == "email" and details["v"]:
                try:
                    EmailValidator()(details["v"])
                except DjangoValidationError as exc:
                    raise serializers.ValidationError(
                        {key: {"v": exc.messages}}
                    ) from exc
        return value

    def validate(self, attrs):
        if self.instance is not None and "slug" in attrs:
            if attrs["slug"] != self.instance.slug:
                raise serializers.ValidationError(
                    {"slug": "slug قابل تغییر نیست"}
                )

        category = attrs.get(
            "category",
            self.instance.category if self.instance is not None else "",
        )
        if category == Business.Category.OTHER:
            category_other = attrs.get(
                "category_other",
                self.instance.category_other
                if self.instance is not None
                else "",
            )
            if not category_other.strip():
                raise serializers.ValidationError(
                    {"category_other": "This field is required for category=other."}
                )
        else:
            attrs["category_other"] = ""

        latitude = attrs.get(
            "latitude",
            self.instance.latitude if self.instance is not None else None,
        )
        longitude = attrs.get(
            "longitude",
            self.instance.longitude if self.instance is not None else None,
        )
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                {"latitude": "Latitude and longitude must be provided together."}
            )
        if latitude is not None and not -90 <= latitude <= 90:
            raise serializers.ValidationError(
                {"latitude": "Latitude must be between -90 and 90."}
            )
        if longitude is not None and not -180 <= longitude <= 180:
            raise serializers.ValidationError(
                {"longitude": "Longitude must be between -180 and 180."}
            )
        return attrs