from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import (
    NotFound,
    PermissionDenied,
    ValidationError,
)

from appointments.models import Appointment, Receipt
from businesses.models import Membership


MAX_RECEIPT_REJECTIONS = 3
RECEIPT_REVIEW_WINDOW = timedelta(hours=12)


def upload_receipt(*, public_id, user, image):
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
        if appointment.status == Appointment.Status.HELD:
            if (
                appointment.occupies_until is None
                or appointment.occupies_until <= now
            ):
                raise ValidationError("This appointment hold has expired.")
        elif appointment.status != Appointment.Status.AWAITING_REUPLOAD:
            raise ValidationError("A receipt cannot be uploaded in this state.")

        receipt = Receipt.objects.create(
            appointment=appointment,
            uploader=user,
            file=image,
        )
        appointment.status = Appointment.Status.PENDING_REVIEW
        appointment.occupies_until = None
        appointment.review_deadline_at = now + RECEIPT_REVIEW_WINDOW
        appointment.save(
            update_fields=[
                "status",
                "occupies_until",
                "review_deadline_at",
                "updated_at",
            ]
        )
        return receipt


def expire_overdue_receipts(business_id):
    now = timezone.now()
    appointment_ids = Appointment.objects.filter(
        business_id=business_id,
        status=Appointment.Status.PENDING_REVIEW,
        review_deadline_at__lte=now,
    ).values_list("pk", flat=True)

    for appointment_id in appointment_ids:
        with transaction.atomic():
            appointment = (
                Appointment.objects.select_for_update()
                .filter(
                    pk=appointment_id,
                    status=Appointment.Status.PENDING_REVIEW,
                    review_deadline_at__lte=timezone.now(),
                )
                .first()
            )
            if appointment is None:
                continue
            appointment.status = Appointment.Status.EXPIRED
            appointment.occupies_until = None
            appointment.status_reason = "Receipt review deadline expired"
            appointment.save(
                update_fields=[
                    "status",
                    "occupies_until",
                    "status_reason",
                    "updated_at",
                ]
            )


def _review_membership(user, business_id):
    membership = Membership.objects.filter(
        user=user,
        business_id=business_id,
        is_active=True,
    ).first()
    if membership is None or not membership.has_permission("receipts.review"):
        raise PermissionDenied("Receipt review permission is required.")
    return membership


def review_receipt(*, receipt_id, business_id, user, approve, reason=""):
    expired = False
    with transaction.atomic():
        receipt = (
            Receipt.objects.select_for_update()
            .filter(pk=receipt_id)
            .first()
        )
        if receipt is None:
            raise NotFound("Receipt not found.")
        if receipt.appointment.business_id != business_id:
            raise PermissionDenied("Receipt belongs to another business.")

        membership = _review_membership(user, business_id)
        appointment = Appointment.objects.select_for_update().get(
            pk=receipt.appointment_id
        )
        if (
            receipt.status != Receipt.Status.PENDING_REVIEW
            or appointment.status != Appointment.Status.PENDING_REVIEW
        ):
            raise ValidationError("This receipt is not pending review.")

        now = timezone.now()
        if (
            appointment.review_deadline_at is not None
            and appointment.review_deadline_at <= now
        ):
            appointment.status = Appointment.Status.EXPIRED
            appointment.occupies_until = None
            appointment.status_reason = "Receipt review deadline expired"
            appointment.save(
                update_fields=[
                    "status",
                    "occupies_until",
                    "status_reason",
                    "updated_at",
                ]
            )
            expired = True
        else:
            receipt.reviewer = membership
            receipt.reviewed_at = now
            if approve:
                receipt.status = Receipt.Status.APPROVED
                appointment.status = Appointment.Status.CONFIRMED
            else:
                receipt.status = Receipt.Status.REJECTED
                receipt.rejection_reason = reason
                appointment.receipt_reject_count += 1
                if appointment.receipt_reject_count >= MAX_RECEIPT_REJECTIONS:
                    appointment.status = Appointment.Status.EXPIRED
                    appointment.occupies_until = None
                    appointment.status_reason = "Receipt rejection limit reached"
                else:
                    appointment.status = Appointment.Status.AWAITING_REUPLOAD
                appointment.review_deadline_at = None
            appointment.save(
                update_fields=[
                    "status",
                    "occupies_until",
                    "receipt_reject_count",
                    "review_deadline_at",
                    "status_reason",
                    "updated_at",
                ]
            )
            receipt.save(
                update_fields=[
                    "status",
                    "reviewed_at",
                    "reviewer",
                    "rejection_reason",
                    "updated_at",
                ]
            )

    if expired:
        raise ValidationError("Receipt review deadline has expired.")
    return receipt
