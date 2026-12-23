from django.db import transaction
from django.utils import timezone

from appointments.models import Appointment, AppointmentLog
from appointments.services.log import log_appointment


def expire_hold_if_needed(appointment):
    with transaction.atomic():
        locked = Appointment.objects.select_for_update().get(pk=appointment.pk)
        now = timezone.now()
        if locked.status != Appointment.Status.HELD:
            return locked
        if locked.occupies_until is not None and locked.occupies_until > now:
            return locked

        locked.status = Appointment.Status.EXPIRED
        locked.status_reason = "مهلت نگهداری نوبت به پایان رسید"
        locked.save(update_fields=["status", "status_reason", "updated_at"])
        log_appointment(
            locked,
            AppointmentLog.Action.EXPIRED,
            actor=None,
            note="نوبت نگهداری به صورت خودکار منقضی شد",
        )
        return locked
