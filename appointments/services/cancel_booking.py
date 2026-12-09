from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

from appointments.models import Appointment, AppointmentLog, Receipt
from appointments.services.log import log_appointment


class CancelValidationError(Exception):
    pass


CANCELLABLE_STATUSES = (
    Appointment.Status.HELD,
    Appointment.Status.PENDING_REVIEW,
    Appointment.Status.AWAITING_REUPLOAD,
    Appointment.Status.CONFIRMED,
)


def refund_rate_for(start_at, now=None):
    """نرخ استرداد بیعانه بر اساس فاصله تا شروع نوبت."""
    now = now or timezone.now()
    hours_before = (start_at - now).total_seconds() / 3600
    if hours_before > 24:
        return Decimal("0.85")
    if hours_before >= 6:
        return Decimal("0.50")
    return Decimal("0")


def cancel_appointment(appointment, by_user):
    """نوبت مشتری رو لغو کن؛ دیکشنری با نرخ و مبلغ استرداد برمی‌گردونه."""
    if appointment.customer_id != by_user.id:
        raise CancelValidationError("این نوبت متعلق به شما نیست")

    expired_hold = False
    result = None
    with transaction.atomic():
        locked = (
            Appointment.objects.select_for_update().get(pk=appointment.pk)
        )
        if locked.customer_id != by_user.id:
            raise CancelValidationError("این نوبت متعلق به شما نیست")
        if (
            appointment.status == Appointment.Status.PENDING_REVIEW
            and locked.status != Appointment.Status.PENDING_REVIEW
        ):
            raise CancelValidationError(
                "وضعیت نوبت هنگام لغو تغییر کرده است"
            )

        now = timezone.now()
        if (
            locked.status == Appointment.Status.HELD
            and (locked.occupies_until is None or locked.occupies_until <= now)
        ):
            locked.status = Appointment.Status.EXPIRED
            locked.save(update_fields=["status", "updated_at"])
            expired_hold = True
        elif locked.status not in CANCELLABLE_STATUSES:
            raise CancelValidationError(
                f"نوبت در وضعیت {locked.get_status_display()} قابل لغو نیست"
            )
        elif locked.start_at <= now:
            raise CancelValidationError("نوبت شروع‌شده یا گذشته قابل لغو نیست")

        if not expired_hold:
            if locked.status == Appointment.Status.CONFIRMED:
                rate = refund_rate_for(locked.start_at, now=now)
                refund_amount = int(
                    (locked.deposit_amount * rate).quantize(
                        Decimal("1"), rounding=ROUND_HALF_UP
                    )
                )
                status_reason = (
                    f"لغو توسط مشتری؛ استرداد {int(rate * 100)}٪ بیعانه"
                )
            else:
                rate = Decimal("0")
                refund_amount = Decimal("0")
                status_reason = (
                    "لغو توسط مشتری؛ بیعانه دریافت یا تایید نشده است"
                )

            locked.status = Appointment.Status.CANCELLED
            locked.status_reason = status_reason
            locked.occupies_until = None
            locked.refund_amount = refund_amount
            locked.refund_rate = rate
            locked.save(
                update_fields=[
                    "status", "status_reason", "occupies_until",
                    "refund_amount", "refund_rate", "updated_at",
                ]
            )
            Receipt.objects.select_for_update().filter(
                appointment=locked,
                status=Receipt.Status.PENDING_REVIEW,
            ).update(
                status=Receipt.Status.CANCELLED,
                updated_at=now,
            )
            log_appointment(
                locked,
                AppointmentLog.Action.CANCELLED,
                actor=by_user,
                note=f"استرداد {int(rate * 100)}٪ بیعانه",
            )

            result = {
                "appointment": locked,
                "refund_rate": rate,
                "refund_amount": refund_amount,
            }

    if expired_hold:
        raise CancelValidationError("مهلت نگهداری نوبت به پایان رسیده است")
    return result