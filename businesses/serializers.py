import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import EmailValidator, URLValidator
from django.conf import settings
from rest_framework import serializers

from businesses.models import Business, BusinessImage, Membership
from businesses.validators import (
    MAX_BUSINESS_IMAGE_SIZE_BYTES,
    sanitize_business_image,
)
from catalog.models import CustomFieldDefinition, Provider, Service, ServiceAddon
from drf_spectacular.utils import extend_schema_field


def unsafe_url_value(value):
    normalized = value.strip().lower()
    return normalized.startswith("javascript:") or normalized.startswith("data:")


class PublicBusinessSerializer(serializers.ModelSerializer):
    banner = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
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

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_gallery_images(self, business):
        return [
            f"{settings.MEDIA_URL}{gallery_image.image.name}"
            for gallery_image in business.gallery_images.all()
        ]

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_banner(self, business):
        return f"{settings.MEDIA_URL}{business.banner.name}" if business.banner else None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_avatar(self, business):
        return f"{settings.MEDIA_URL}{business.avatar.name}" if business.avatar else None

    @extend_schema_field(serializers.DictField(child=serializers.CharField()))
    def get_contacts(self, business):
        contacts = business.contacts if isinstance(business.contacts, dict) else {}
        allowed_keys = {
            "phone",
            "whatsapp",
            "telegram",
            "instagram",
            "website",
            "email",
        }
        return {
            key: value
            for key, value in contacts.items()
            if key in allowed_keys
            and isinstance(value, str)
            and value.strip()
            and not unsafe_url_value(value)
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
        owner_profile = (
            business.owner_profile
            if isinstance(business.owner_profile, dict)
            else {}
        )
        return {
            key: details["v"]
            for key, details in owner_profile.items()
            if key in allowed_keys
            and isinstance(details, dict)
            and details.get("on") is True
            and isinstance(details.get("v"), str)
            and details["v"].strip()
            and not unsafe_url_value(details["v"])
        }

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_owner_photo(self, business):
        if not business.owner_photo_visible or not business.owner_photo:
            return None
        return f"{settings.MEDIA_URL}{business.owner_photo.name}"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.service_mode == Business.ServiceMode.REMOTE:
            data.pop("address")
            data.pop("latitude")
            data.pop("longitude")
        if not instance.owner_photo_visible:
            data.pop("owner_photo")
        return data


class PublicBusinessCardSerializer(serializers.ModelSerializer):
    avatar = serializers.SerializerMethodField()
    banner = serializers.SerializerMethodField()

    class Meta:
        model = Business
        fields = [
            "id",
            "name",
            "slug",
            "category",
            "category_other",
            "theme_color",
            "short_description",
            "city",
            "province",
            "service_mode",
            "avatar",
            "banner",
        ]

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_avatar(self, business):
        return f"{settings.MEDIA_URL}{business.avatar.name}" if business.avatar else None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_banner(self, business):
        return f"{settings.MEDIA_URL}{business.banner.name}" if business.banner else None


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
        return sanitize_business_image(value)


class UpdatePreservingBooleanField(serializers.BooleanField):
    def get_value(self, dictionary):
        if getattr(self.root, "instance", None) is not None:
            from rest_framework.fields import empty
            if hasattr(dictionary, "get") and self.field_name not in dictionary:
                return empty
        return super().get_value(dictionary)

    def validate_empty_values(self, data):
        if getattr(self.root, "instance", None) is not None:
            from rest_framework.fields import empty
            if data is empty:
                raise serializers.SkipField()
        return super().validate_empty_values(data)


class BusinessSerializer(serializers.ModelSerializer):
    is_active = UpdatePreservingBooleanField(required=False, default=True)
    theme_color = serializers.CharField(required=False)
    category = serializers.ChoiceField(
        choices=Business.Category.choices,
        required=False,
        allow_blank=True,
    )
    city = serializers.CharField(required=False, allow_blank=True, max_length=100)
    province = serializers.CharField(required=False, allow_blank=True, max_length=100)
    service_mode = serializers.ChoiceField(
        choices=Business.ServiceMode.choices,
        required=False,
    )
    owner_photo_visible = UpdatePreservingBooleanField(required=False)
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
    address = serializers.CharField(required=False, allow_blank=True, max_length=500)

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

    def validate_banner(self, value):
        if value is None:
            return value
        return sanitize_business_image(value)

    def validate_avatar(self, value):
        if value is None:
            return value
        return sanitize_business_image(value)

    def validate_owner_photo(self, value):
        if value is None:
            return value
        return sanitize_business_image(value)

    def validate_address(self, value):
        if unsafe_url_value(value):
            raise serializers.ValidationError(
                "Unsafe URL values are not allowed."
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
            if unsafe_url_value(contact):
                raise serializers.ValidationError(
                    {key: "Unsafe URL values are not allowed."}
                )
            limits = {
                "phone": 20,
                "whatsapp": 20,
                "telegram": 64,
                "instagram": 64,
                "website": 200,
                "email": 254,
            }
            if len(contact) > limits[key]:
                raise serializers.ValidationError(
                    {key: f"Maximum length is {limits[key]} characters."}
                )
            if key in {"phone", "whatsapp"} and contact:
                if re.fullmatch(r"[0-9+ \-]+", contact) is None:
                    raise serializers.ValidationError(
                        {key: "Use only digits, +, spaces and dashes."}
                    )
                digits = re.sub(r"\D", "", contact)
                if len(digits) < 7:
                    raise serializers.ValidationError(
                        {key: "Phone number must contain at least 7 digits."}
                    )
            if key in {"telegram", "instagram"} and contact:
                handle = contact.lstrip("@")
                if re.fullmatch(r"[A-Za-z0-9_.]+", handle) is None:
                    raise serializers.ValidationError(
                        {key: "Use letters, digits, underscore and dot."}
                    )
            if key == "email" and contact:
                try:
                    EmailValidator()(contact)
                except DjangoValidationError as exc:
                    raise serializers.ValidationError({key: exc.messages}) from exc
            if key == "website" and contact:
                if not contact.startswith("https://"):
                    raise serializers.ValidationError(
                        {key: "Website must use HTTPS."}
                    )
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
            if unsafe_url_value(details["v"]):
                raise serializers.ValidationError(
                    {key: "Unsafe URL values are not allowed."}
                )
            limits = {
                "name": 100,
                "bio": 1000,
                "edu": 200,
                "exp": 200,
                "license": 200,
                "phone": 20,
                "email": 254,
            }
            if len(details["v"]) > limits[key]:
                raise serializers.ValidationError(
                    {key: {"v": f"Maximum length is {limits[key]} characters."}}
                )
            if key == "phone" and details["v"]:
                if re.fullmatch(r"[0-9+ \-]+", details["v"]) is None:
                    raise serializers.ValidationError(
                        {key: {"v": "Use only digits, +, spaces and dashes."}}
                    )
                digits = re.sub(r"\D", "", details["v"])
                if len(digits) < 7:
                    raise serializers.ValidationError(
                        {key: {"v": "Phone number must contain at least 7 digits."}}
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

    def to_representation(self, instance):
        data = super().to_representation(instance)
        view = self.context.get("view")
        request = self.context.get("request")
        if view is not None and getattr(view, "action", None) == "list":
            is_owner = Membership.objects.filter(
                user=request.user,
                business=instance,
                role=Membership.Role.OWNER,
                is_active=True,
            ).exists()
            if not is_owner:
                return {
                    key: data[key]
                    for key in (
                        "id",
                        "name",
                        "slug",
                        "city",
                        "is_active",
                        "category",
                        "theme_color",
                        "avatar",
                    )
                }
        return data