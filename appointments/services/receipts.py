from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import (
    NotFound,
    PermissionDenied,
    ValidationError,
)

from appointments.models import Appointment, AppointmentLog, Receipt
from appointments.services.log import log_appointment
from businesses.models import Membership


MAX_RECEIPT_REJECTIONS = 3
RECEIPT_REVIEW_WINDOW = timedelta(hours=12)


def _expire_locked_appointment(
    appointment,
    *,
    actor=None,
    note=None,
    reason="Receipt review deadline expired",
):
    now = timezone.now()
    pending_receipts = Receipt.objects.select_for_update().filter(
        appointment=appointment,
        status=Receipt.Status.PENDING_REVIEW,
    )
    for receipt in pending_receipts:
        receipt.status = Receipt.Status.EXPIRED
        receipt.reviewed_at = now
        receipt.save(update_fields=["status", "reviewed_at", "updated_at"])

    appointment.status = Appointment.Status.EXPIRED
    appointment.occupies_until = None
    appointment.status_reason = reason
    appointment.save(
        update_fields=[
            "status",
            "occupies_until",
            "status_reason",
            "updated_at",
        ]
    )
    log_appointment(
        appointment,
        AppointmentLog.Action.RECEIPT_EXPIRED,
        actor=actor,
        note=note or "Receipt review window expired",
    )


def upload_receipt(*, public_id, user, image):
    expired = False
    started = False
    with transaction.atomic():
        appointment = (
            Appointment.objects.select_for_update()
            .filter(public_id=public_id)
            .first()
        )
        if appointment is None:
            raise NotFound("Appointment not found.")
        if appointment.customer_id != user.pk:
            raise PermissionDenied("You do not own this appointment.")

        now = timezone.now()
        if appointment.status not in {
            Appointment.Status.HELD,
            Appointment.Status.AWAITING_REUPLOAD,
        }:
            raise ValidationError("A receipt cannot be uploaded in this state.")
        if appointment.start_at <= now:
            _expire_locked_appointment(
                appointment,
                actor=user,
                note="Receipt upload attempted after appointment start",
                reason="Appointment had already started",
            )
            started = True
        elif appointment.status == Appointment.Status.HELD:
            if (
                appointment.occupies_until is None
                or appointment.occupies_until <= now
            ):
                raise ValidationError("This appointment hold has expired.")
        elif appointment.status == Appointment.Status.AWAITING_REUPLOAD:
            if (
                appointment.review_deadline_at is None
                or appointment.review_deadline_at <= now
            ):
                _expire_locked_appointment(
                    appointment,
                    actor=user,
                    note="Receipt reupload attempted after review deadline",
                )
                expired = True

        if not started and not expired:
            first_upload = appointment.status == Appointment.Status.HELD
            receipt = Receipt.objects.create(
                appointment=appointment,
                uploader=user,
                file=image,
            )
            appointment.status = Appointment.Status.PENDING_REVIEW
            appointment.occupies_until = None
            if first_upload:
                appointment.review_deadline_at = min(
                    now + RECEIPT_REVIEW_WINDOW,
                    appointment.start_at,
                )
            appointment.save(
                update_fields=[
                    "status",
                    "occupies_until",
                    "review_deadline_at",
                    "updated_at",
                ]
            )
            log_appointment(
                appointment,
                AppointmentLog.Action.RECEIPT_UPLOADED,
                actor=user,
                note=f"Receipt {receipt.pk} uploaded",
            )

    if started:
        raise ValidationError("Appointment has already started.")
    if expired:
        raise ValidationError("Receipt review window has expired.")
    return receipt


def expire_overdue_receipts(business_id):
    """Sweep overdue receipts for this business.

    The sweep can expire appointments belonging to other customers.
    """
    now = timezone.now()
    appointment_ids = Appointment.objects.filter(
        business_id=business_id,
        status__in=[
            Appointment.Status.PENDING_REVIEW,
            Appointment.Status.AWAITING_REUPLOAD,
        ],
        review_deadline_at__isnull=False,
        review_deadline_at__lte=now,
    ).values_list("pk", flat=True)

    for appointment_id in appointment_ids:
        with transaction.atomic():
            appointment = (
                Appointment.objects.select_for_update()
                .filter(
                    pk=appointment_id,
                    business_id=business_id,
                    status__in=[
                        Appointment.Status.PENDING_REVIEW,
                        Appointment.Status.AWAITING_REUPLOAD,
                    ],
                    review_deadline_at__isnull=False,
                    review_deadline_at__lte=timezone.now(),
                )
                .first()
            )
            if appointment is not None:
                _expire_locked_appointment(appointment)


def _review_membership(user, business_id):
    membership = Membership.objects.filter(
        user=user,
        business_id=business_id,
        is_active=True,
    ).first()
    if membership is None or not membership.has_permission("receipts.review"):
        raise PermissionDenied("Receipt review permission is required.")
    return membership


def review_receipt(
    *,
    receipt_id,
    business_id,
    user,
    approve,
    reason="",
    verified_amount=None,
):
    reference = (
        Receipt.objects.filter(pk=receipt_id)
        .values("appointment_id")
        .first()
    )
    if reference is None:
        raise NotFound("Receipt not found.")

    expired = False
    started = False
    with transaction.atomic():
        appointment = (
            Appointment.objects.select_for_update()
            .filter(pk=reference["appointment_id"])
            .first()
        )
        if appointment is None:
            raise NotFound("Receipt not found.")
        receipt = (
            Receipt.objects.select_for_update()
            .filter(pk=receipt_id, appointment=appointment)
            .first()
        )
        if receipt is None or appointment.business_id != business_id:
            raise NotFound("Receipt not found.")

        membership = _review_membership(user, business_id)
        if (
            receipt.status != Receipt.Status.PENDING_REVIEW
            or appointment.status != Appointment.Status.PENDING_REVIEW
        ):
            raise ValidationError("This receipt is not pending review.")

        now = timezone.now()
        if appointment.start_at <= now:
            _expire_locked_appointment(
                appointment,
                actor=user,
                note="Receipt review attempted after appointment start",
                reason="Appointment had already started",
            )
            started = True
        elif (
            appointment.review_deadline_at is None
            or appointment.review_deadline_at <= now
        ):
            _expire_locked_appointment(
                appointment,
                actor=user,
                note="Receipt review window expired",
            )
            expired = True
        else:
            if approve:
                if (
                    isinstance(verified_amount, bool)
                    or not isinstance(verified_amount, int)
                    or verified_amount <= 0
                    or verified_amount > 9223372036854775807
                ):
                    raise ValidationError(
                        {"verified_amount": "A positive integer is required."}
                    )
                if verified_amount < appointment.deposit_amount:
                    raise ValidationError(
                        {
                            "verified_amount": (
                                "The verified amount cannot be less than "
                                "the appointment deposit."
                            )
                        }
                    )
                receipt.status = Receipt.Status.APPROVED
                receipt.verified_amount = verified_amount
                appointment.status = Appointment.Status.CONFIRMED
                action = AppointmentLog.Action.RECEIPT_APPROVED
                note = f"Receipt {receipt.pk} approved"
            else:
                reason = reason.strip()
                if not reason:
                    raise ValidationError({"reason": "A reason is required."})
                receipt.status = Receipt.Status.REJECTED
                receipt.rejection_reason = reason
                appointment.receipt_reject_count += 1
                action = AppointmentLog.Action.RECEIPT_REJECTED
                note = f"Receipt {receipt.pk} rejected"
                if appointment.receipt_reject_count >= MAX_RECEIPT_REJECTIONS:
                    appointment.status = Appointment.Status.EXPIRED
                    appointment.occupies_until = None
                    appointment.status_reason = "Receipt rejection limit reached"
                else:
                    appointment.status = Appointment.Status.AWAITING_REUPLOAD

            receipt.reviewer = membership
            receipt.reviewed_at = now
            receipt.save(
                update_fields=[
                    "status",
                    "verified_amount",
                    "reviewed_at",
                    "reviewer",
                    "rejection_reason",
                    "updated_at",
                ]
            )
            appointment.save(
                update_fields=[
                    "status",
                    "occupies_until",
                    "receipt_reject_count",
                    "status_reason",
                    "updated_at",
                ]
            )
            log_appointment(appointment, action, actor=user, note=note)

    if started:
        raise ValidationError("Appointment has already started.")
    if expired:
        raise ValidationError("Receipt review window has expired.")
    return receipt
