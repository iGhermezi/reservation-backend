from copy import copy
from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from appointments.services.active_appointments import active_appointments
from catalog.models import Provider, TimeOff, WorkingHour


def _active_appointments(provider):
    return active_appointments(provider=provider)


def has_active_appointment_in_working_hour(working_hour, provider=None):
    provider = provider or working_hour.provider
    appointments = _active_appointments(provider)
    for appointment in appointments:
        local_start = timezone.localtime(appointment.start_at)
        local_end = timezone.localtime(appointment.end_at)
        current_date = local_start.date()
        while current_date <= local_end.date():
            weekday = (current_date.weekday() + 2) % 7
            if weekday == working_hour.weekday:
                interval_start = timezone.make_aware(
                    datetime.combine(current_date, working_hour.start_time)
                )
                interval_end = timezone.make_aware(
                    datetime.combine(current_date, working_hour.end_time)
                )
                if (
                    appointment.start_at < interval_end
                    and appointment.end_at > interval_start
                ):
                    return True
            current_date += timedelta(days=1)
    return False


def _raise_model_validation(instance):
    try:
        instance.full_clean(exclude=["provider"], validate_unique=False)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.message_dict) from exc


def _working_hour_intervals(provider, weekday, excluded_pk=None, replacement=None):
    hours = WorkingHour.objects.filter(provider=provider, weekday=weekday)
    if excluded_pk is not None:
        hours = hours.exclude(pk=excluded_pk)
    intervals = [(hour.start_time, hour.end_time) for hour in hours]
    if replacement is not None and replacement.weekday == weekday:
        intervals.append((replacement.start_time, replacement.end_time))
    return intervals


def _working_hours_cover(intervals, appointment):
    start = timezone.localtime(appointment.start_at)
    end = timezone.localtime(appointment.end_at)
    if start.date() != end.date():
        return False
    for start_time, end_time in intervals:
        interval_start = timezone.make_aware(
            datetime.combine(start.date(), start_time)
        )
        interval_end = timezone.make_aware(
            datetime.combine(start.date(), end_time)
        )
        if interval_start <= appointment.start_at and interval_end >= appointment.end_at:
            return True
    return False


def _validate_working_hour_bookings(instance, provider):
    affected_weekdays = {instance.weekday}
    if instance.pk:
        old_weekday = WorkingHour.objects.get(pk=instance.pk).weekday
        affected_weekdays.add(old_weekday)

    appointments = _active_appointments(provider)
    for appointment in appointments:
        appointment_weekday = (
            timezone.localtime(appointment.start_at).date().weekday() + 2
        ) % 7
        if appointment_weekday not in affected_weekdays:
            continue

        before = _working_hour_intervals(
            provider,
            appointment_weekday,
        )
        after = _working_hour_intervals(
            provider,
            appointment_weekday,
            excluded_pk=instance.pk,
            replacement=instance,
        )
        if _working_hours_cover(before, appointment) and not _working_hours_cover(
            after, appointment
        ):
            raise serializers.ValidationError(
                "این تغییر ساعت کاری با یک نوبت فعال تداخل دارد"
            )


def _time_off_interval(instance):
    start_time = instance.start_time or time.min
    end_time = instance.end_time or time.max
    start = timezone.make_aware(datetime.combine(instance.date, start_time))
    end = timezone.make_aware(datetime.combine(instance.date, end_time))
    return start, end


def _intervals_overlap(first, second):
    return first[0] < second[1] and first[1] > second[0]


def _validate_time_off_bookings(instance, provider):
    proposed = _time_off_interval(instance)
    previous = None
    if instance.pk:
        old = TimeOff.objects.get(pk=instance.pk)
        previous = _time_off_interval(old)

    day_start = timezone.make_aware(datetime.combine(instance.date, time.min))
    day_end = timezone.make_aware(datetime.combine(instance.date, time.max))
    appointments = _active_appointments(provider).filter(
        start_at__lt=day_end,
        end_at__gt=day_start,
    )
    for appointment in appointments:
        appointment_interval = (appointment.start_at, appointment.end_at)
        if _intervals_overlap(proposed, appointment_interval) and (
            previous is None
            or not _intervals_overlap(previous, appointment_interval)
        ):
            raise serializers.ValidationError(
                "این تغییر مرخصی با یک نوبت فعال تداخل دارد"
            )


def _validate_schedule_instance(instance, provider):
    instance.provider = provider
    _raise_model_validation(instance)
    if isinstance(instance, WorkingHour):
        _validate_working_hour_bookings(instance, provider)
    else:
        _validate_time_off_bookings(instance, provider)


def _save_schedule_instance(serializer, model, validated_data):
    instance = copy(serializer.instance) if serializer.instance else model()
    for field, value in validated_data.items():
        setattr(instance, field, value)
    provider = instance.provider

    with transaction.atomic():
        provider = Provider.objects.select_for_update().get(pk=provider.pk)
        if serializer.instance is not None:
            try:
                instance = model.objects.select_for_update().get(pk=instance.pk)
            except model.DoesNotExist as exc:
                raise serializers.ValidationError("ردیف پیدا نشد") from exc
            instance.refresh_from_db()
            for field, value in validated_data.items():
                setattr(instance, field, value)
        _validate_schedule_instance(instance, provider)
        if serializer.instance is not None:
            instance.save(update_fields=[*validated_data, "updated_at"])
        else:
            instance.save()
    return instance


class WorkingHourSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkingHour
        fields = ["id", "weekday", "start_time", "end_time"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        instance = copy(self.instance) if self.instance else WorkingHour()
        for field, value in attrs.items():
            setattr(instance, field, value)
        provider = self.context.get("provider")
        if provider is not None:
            _validate_schedule_instance(instance, provider)
        return attrs

    def create(self, validated_data):
        validated_data["provider"] = self.context["provider"]
        return _save_schedule_instance(self, WorkingHour, validated_data)

    def update(self, instance, validated_data):
        return _save_schedule_instance(self, WorkingHour, validated_data)


class TimeOffSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeOff
        fields = ["id", "date", "start_time", "end_time"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        instance = copy(self.instance) if self.instance else TimeOff()
        for field, value in attrs.items():
            setattr(instance, field, value)
        provider = self.context.get("provider")
        if provider is not None:
            _validate_schedule_instance(instance, provider)
        return attrs

    def create(self, validated_data):
        validated_data["provider"] = self.context["provider"]
        return _save_schedule_instance(self, TimeOff, validated_data)

    def update(self, instance, validated_data):
        return _save_schedule_instance(self, TimeOff, validated_data)
