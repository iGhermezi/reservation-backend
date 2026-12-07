from django.utils import timezone

from appointments.models import Appointment


ACTIVE_APPOINTMENT_STATUSES = (
    Appointment.Status.HELD,
    Appointment.Status.PENDING_REVIEW,
    Appointment.Status.AWAITING_REUPLOAD,
    Appointment.Status.CONFIRMED,
)


def active_appointments(*, provider=None, service=None, business=None, now=None):
    now = now or timezone.now()
    queryset = Appointment.objects.filter(status__in=ACTIVE_APPOINTMENT_STATUSES)
    if provider is not None:
        queryset = queryset.filter(provider=provider)
    if service is not None:
        queryset = queryset.filter(service=service)
    if business is not None:
        queryset = queryset.filter(business=business)
    queryset = queryset.filter(end_at__gt=now).exclude(
        status=Appointment.Status.HELD,
        occupies_until__isnull=True,
    ).exclude(
        status=Appointment.Status.HELD,
        occupies_until__lt=now,
    )
    return queryset
