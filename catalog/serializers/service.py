from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import Http404
from rest_framework import serializers

from appointments.models import Appointment
from appointments.services.active_appointments import active_appointments
from catalog.models import Provider, Service
from scheduling.services.duration import resolve_duration


def active_service_appointments(service):
    return active_appointments(service=service)


def can_deactivate(service):
    return not active_service_appointments(service).exists()


def _validate_existing_appointments(instance, original, attrs):
    if original is None:
        return

    appointments = list(active_service_appointments(original))
    if (
        "capacity" in attrs
        and attrs["capacity"] < original.capacity
        and appointments
    ):
        events_by_provider = {}
        for appointment in appointments:
            events_by_provider.setdefault(appointment.provider_id, []).extend(
                [(appointment.start_at, 1), (appointment.end_at, -1)]
            )
        maximum = 0
        for events in events_by_provider.values():
            concurrent = 0
            for _, change in sorted(events, key=lambda event: (event[0], event[1])):
                concurrent += change
                maximum = max(maximum, concurrent)
        if instance.capacity < maximum:
            raise serializers.ValidationError(
                {"capacity": "ظرفیت از تعداد نوبت‌های فعال هم‌زمان کمتر است"}
            )

    duration_fields = {
        "duration_type",
        "duration_minutes",
        "min_minutes",
        "max_minutes",
        "step_minutes",
    }
    if duration_fields.intersection(attrs):
        for appointment in appointments:
            try:
                resolve_duration(instance, appointment.duration_minutes)
            except ValueError as exc:
                raise serializers.ValidationError(
                    {"duration_minutes": "تغییر مدت با یک نوبت فعال سازگار نیست"}
                ) from exc

    if "providers" in attrs:
        provider_ids = {provider.id for provider in attrs["providers"]}
        if any(
            appointment.provider_id not in provider_ids
            for appointment in appointments
        ):
            raise serializers.ValidationError(
                {"providers": "ارائه‌دهنده یک نوبت فعال را نمی‌توان حذف کرد"}
            )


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
                if not provider.is_active:
                    raise serializers.ValidationError(
                        "ارائه‌دهنده غیرفعال است"
                    )
                if provider.business_id != business.id:
                    raise serializers.ValidationError(
                        "ارائه‌دهنده باید متعلق به همین کسب‌وکار باشد"
                    )
        return value

    def validate(self, attrs):
        instance = copy(self.instance) if self.instance else Service()
        for field, value in attrs.items():
            if field == "providers":
                continue
            setattr(instance, field, value)
        business = self.context.get("business")
        if business is not None:
            instance.business = business
        name = attrs.get("name", getattr(instance, "name", None))
        if self.instance is None and name and business is not None:
            exists = Service.objects.filter(
                business=business, name=name, is_active=True
            ).exclude(pk=instance.pk or 0).exists()
            if exists:
                raise serializers.ValidationError(
                    {"name": "خدمتی با این نام در این کسب‌وکار وجود دارد"}
                )
        if self.instance is None:
            try:
                instance.full_clean(exclude=["providers"], validate_unique=False)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict)
        return attrs

    def update(self, instance, validated_data):
        provider_values = validated_data.pop("providers", None)
        with transaction.atomic():
            try:
                Service.objects.select_for_update().get(pk=instance.pk)
            except Service.DoesNotExist as exc:
                raise Http404 from exc
            instance.refresh_from_db()

            provider_ids = set(instance.providers.values_list("id", flat=True))
            if provider_values is not None:
                provider_ids.update(provider.id for provider in provider_values)
            locked_providers = list(
                Provider.objects.select_for_update()
                .filter(id__in=provider_ids)
                .order_by("id")
            )
            if provider_values is not None:
                providers_by_id = {provider.pk: provider for provider in locked_providers}
                if len(providers_by_id) != len(provider_ids) or any(
                    not providers_by_id[provider.pk].is_active
                    or providers_by_id[provider.pk].business_id != instance.business_id
                    for provider in provider_values
                ):
                    raise serializers.ValidationError(
                        {"providers": "ارائه‌دهنده باید فعال و متعلق به همین کسب‌وکار باشد"}
                    )
                provider_values = [
                    providers_by_id[provider.pk] for provider in provider_values
                ]

            candidate = copy(instance)
            for field, value in validated_data.items():
                setattr(candidate, field, value)
            name_changed = candidate.name != instance.name
            activating = not instance.is_active and candidate.is_active
            deactivating = (
                "is_active" in validated_data
                and instance.is_active
                and candidate.is_active is False
            )
            if deactivating and active_service_appointments(instance).exists():
                raise serializers.ValidationError(
                    {"is_active": "خدمتی که نوبت فعال دارد قابل غیرفعال‌سازی نیست"}
                )
            if candidate.is_active and (name_changed or activating) and candidate.name and Service.objects.filter(
                business_id=candidate.business_id,
                name=candidate.name,
                is_active=True,
            ).exclude(pk=candidate.pk).exists():
                raise serializers.ValidationError(
                    {"name": "خدمتی با این نام در این کسب‌وکار وجود دارد"}
                )
            try:
                candidate.full_clean(exclude=["providers"], validate_unique=False)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict) from exc
            compatibility_attrs = dict(validated_data)
            if provider_values is not None:
                compatibility_attrs["providers"] = provider_values
            _validate_existing_appointments(
                candidate, instance, compatibility_attrs
            )

            for field, value in validated_data.items():
                setattr(instance, field, value)
            if validated_data:
                instance.save(update_fields=[*validated_data, "updated_at"])
            if provider_values is not None:
                instance.providers.set(provider_values)
        return instance