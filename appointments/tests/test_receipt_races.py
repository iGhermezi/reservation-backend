from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from io import BytesIO
from threading import Barrier, Event
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections, connection, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APIClient

from accounts.models import User
from appointments.models import Appointment, Receipt
from appointments.services.cancel_booking import (
    CancelValidationError,
    cancel_appointment,
)
from appointments.services.receipts import (
    expire_overdue_receipts,
    review_receipt,
    upload_receipt,
)
from businesses.models import Business, Membership
from catalog.models import Provider, Service


class ReceiptRaceTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.media_override = override_settings(
            MEDIA_ROOT=self.media_directory.name
        )
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.customer = User.objects.create_user(
            "+989120000490",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.reviewer = User.objects.create_user(
            "+989120000491",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Receipt race business",
            slug="receipt-race-business",
            city="Tehran",
        )
        self.membership = Membership.objects.create(
            user=self.reviewer,
            business=self.business,
            role=Membership.Role.STAFF,
            permissions=["receipts.review"],
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Receipt race provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Receipt race service",
            price=50000,
            duration_minutes=30,
        )
        self.service.providers.add(self.provider)
        start = timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=7), time(10))
        )
        self.appointment = Appointment.objects.create(
            business=self.business,
            customer=self.customer,
            provider=self.provider,
            service=self.service,
            start_at=start,
            end_at=start + timedelta(minutes=30),
            duration_minutes=30,
            price_final=50000,
            deposit_amount=10000,
            status=Appointment.Status.HELD,
            occupies_until=timezone.now() + timedelta(minutes=10),
        )

    def uploaded_image(self, name):
        image_buffer = BytesIO()
        Image.new("RGB", (4, 4), color="white").save(
            image_buffer,
            format="PNG",
        )
        return SimpleUploadedFile(
            name,
            image_buffer.getvalue(),
            content_type="image/png",
        )

    def parallel_call(self, barrier, callback):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return callback()
        finally:
            close_old_connections()

    def receipt_for_review(self, name):
        return upload_receipt(
            public_id=self.appointment.public_id,
            user=self.customer,
            image=self.uploaded_image(name),
        )

    def approval_url(self, receipt_id):
        return (
            f"/api/v1/businesses/{self.business.pk}/receipts/"
            f"{receipt_id}/approve/"
        )

    def sweep_while_updating_locked_appointment(self, **updates):
        select_for_update_started = Event()

        def sweep():
            close_old_connections()
            try:
                def observe_lock(execute, sql, params, many, context):
                    if (
                        "appointments_appointment" in sql.lower()
                        and "FOR UPDATE" in sql.upper()
                    ):
                        select_for_update_started.set()
                    return execute(sql, params, many, context)

                with connection.execute_wrapper(observe_lock):
                    expire_overdue_receipts(self.business.pk)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=1) as executor:
            with transaction.atomic():
                Appointment.objects.select_for_update().get(pk=self.appointment.pk)
                sweep_future = executor.submit(sweep)
                observed_lock = select_for_update_started.wait(timeout=5)
                for field, value in updates.items():
                    setattr(self.appointment, field, value)
                self.appointment.save(update_fields=list(updates))
            sweep_future.result(timeout=20)
        return observed_lock

    def test_concurrent_uploads_create_exactly_one_pending_receipt(self):
        barrier = Barrier(2)

        def upload(filename):
            try:
                receipt = self.parallel_call(
                    barrier,
                    lambda: upload_receipt(
                        public_id=self.appointment.public_id,
                        user=self.customer,
                        image=self.uploaded_image(filename),
                    ),
                )
                return ("created", receipt.pk)
            except ValidationError:
                return ("rejected", None)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(
                executor.map(upload, ["race-1.png", "race-2.png"])
            )

        self.assertEqual(
            sorted(result for result, _receipt_id in results),
            ["created", "rejected"],
        )
        self.assertEqual(
            Receipt.objects.filter(
                appointment=self.appointment,
                status=Receipt.Status.PENDING_REVIEW,
            ).count(),
            1,
        )

    def test_simultaneous_approve_and_reject_have_one_winner(self):
        receipt = upload_receipt(
            public_id=self.appointment.public_id,
            user=self.customer,
            image=self.uploaded_image("review-race.png"),
        )
        barrier = Barrier(2)

        def review(approve):
            try:
                result = self.parallel_call(
                    barrier,
                    lambda: review_receipt(
                        receipt_id=receipt.pk,
                        business_id=self.business.pk,
                        user=self.reviewer,
                        approve=approve,
                        reason="" if approve else "Unreadable",
                        verified_amount=10000 if approve else None,
                    ),
                )
                return ("success", result.status)
            except ValidationError:
                return ("rejected", None)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(review, [True, False]))

        self.assertEqual(
            sorted(result for result, _status in results),
            ["rejected", "success"],
        )
        self.appointment.refresh_from_db()
        self.assertIn(
            self.appointment.status,
            [
                Appointment.Status.CONFIRMED,
                Appointment.Status.AWAITING_REUPLOAD,
            ],
        )

    def test_simultaneous_rejections_increment_count_once(self):
        receipt = upload_receipt(
            public_id=self.appointment.public_id,
            user=self.customer,
            image=self.uploaded_image("double-reject.png"),
        )
        barrier = Barrier(2)

        def reject(reason):
            try:
                return self.parallel_call(
                    barrier,
                    lambda: review_receipt(
                        receipt_id=receipt.pk,
                        business_id=self.business.pk,
                        user=self.reviewer,
                        approve=False,
                        reason=reason,
                    ),
                )
            except ValidationError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(reject, ["Rejected A", "Rejected B"]))

        self.assertEqual(sum(result is not None for result in results), 1)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.receipt_reject_count, 1)
        self.assertEqual(self.appointment.status, Appointment.Status.AWAITING_REUPLOAD)

    def test_upload_racing_review_keeps_one_consistent_receipt_state(self):
        receipt = upload_receipt(
            public_id=self.appointment.public_id,
            user=self.customer,
            image=self.uploaded_image("upload-review-race.png"),
        )
        barrier = Barrier(2)

        def redundant_upload():
            try:
                return self.parallel_call(
                    barrier,
                    lambda: upload_receipt(
                        public_id=self.appointment.public_id,
                        user=self.customer,
                        image=self.uploaded_image("racing-upload.png"),
                    ),
                )
            except ValidationError:
                return None

        def approve():
            try:
                return self.parallel_call(
                    barrier,
                    lambda: review_receipt(
                        receipt_id=receipt.pk,
                        business_id=self.business.pk,
                        user=self.reviewer,
                        approve=True,
                        verified_amount=10000,
                    ),
                )
            except ValidationError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            upload_future = executor.submit(redundant_upload)
            review_future = executor.submit(approve)
            upload_result = upload_future.result(timeout=20)
            review_result = review_future.result(timeout=20)

        self.assertIsNone(upload_result)
        self.assertIsNotNone(review_result)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.CONFIRMED)
        self.assertEqual(
            Receipt.objects.filter(appointment=self.appointment).count(),
            1,
        )

    def test_cancel_racing_approve_has_one_winner_and_consistent_state(self):
        receipt = self.receipt_for_review("cancel-approve-race.png")
        stale_appointment = Appointment.objects.get(pk=self.appointment.pk)
        barrier = Barrier(2)

        def cancel():
            try:
                return self.parallel_call(
                    barrier,
                    lambda: cancel_appointment(
                        stale_appointment,
                        by_user=self.customer,
                    ),
                )
            except CancelValidationError:
                return None

        def approve():
            try:
                return self.parallel_call(
                    barrier,
                    lambda: review_receipt(
                        receipt_id=receipt.pk,
                        business_id=self.business.pk,
                        user=self.reviewer,
                        approve=True,
                        verified_amount=10000,
                    ),
                )
            except ValidationError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            cancel_future = executor.submit(cancel)
            approve_future = executor.submit(approve)
            cancel_result = cancel_future.result(timeout=20)
            approve_result = approve_future.result(timeout=20)

        self.assertEqual(
            sum(result is not None for result in (cancel_result, approve_result)),
            1,
        )
        self.appointment.refresh_from_db()
        receipt.refresh_from_db()
        if cancel_result is not None:
            self.assertEqual(self.appointment.status, Appointment.Status.CANCELLED)
            self.assertEqual(receipt.status, Receipt.Status.CANCELLED)
        else:
            self.assertEqual(self.appointment.status, Appointment.Status.CONFIRMED)
            self.assertEqual(receipt.status, Receipt.Status.APPROVED)

    def test_expiry_racing_approve_rejects_approval_after_deadline(self):
        receipt = self.receipt_for_review("expiry-approve-race.png")
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        barrier = Barrier(2)

        def expire():
            return self.parallel_call(
                barrier,
                lambda: expire_overdue_receipts(self.business.pk),
            )

        def approve():
            def post_approval():
                client = APIClient()
                client.force_authenticate(self.reviewer)
                return client.post(
                    self.approval_url(receipt.pk),
                    {"verified_amount": 10000},
                    format="json",
                ).status_code

            return self.parallel_call(barrier, post_approval)

        with ThreadPoolExecutor(max_workers=2) as executor:
            expiry_future = executor.submit(expire)
            approval_future = executor.submit(approve)
            expiry_future.result(timeout=20)
            approval_status = approval_future.result(timeout=20)

        self.assertEqual(approval_status, 400)
        self.appointment.refresh_from_db()
        receipt.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)
        self.assertEqual(receipt.status, Receipt.Status.EXPIRED)

    def test_expiry_sweep_racing_approval_before_deadline_allows_approval(self):
        receipt = self.receipt_for_review("early-approve-race.png")
        barrier = Barrier(2)

        def expire():
            return self.parallel_call(
                barrier,
                lambda: expire_overdue_receipts(self.business.pk),
            )

        def approve():
            def post_approval():
                client = APIClient()
                client.force_authenticate(self.reviewer)
                return client.post(
                    self.approval_url(receipt.pk),
                    {"verified_amount": 10000},
                    format="json",
                ).status_code

            return self.parallel_call(barrier, post_approval)

        with ThreadPoolExecutor(max_workers=2) as executor:
            expiry_future = executor.submit(expire)
            approval_future = executor.submit(approve)
            expiry_future.result(timeout=20)
            approval_status = approval_future.result(timeout=20)

        self.assertEqual(approval_status, 200)
        self.appointment.refresh_from_db()
        receipt.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.CONFIRMED)
        self.assertEqual(receipt.status, Receipt.Status.APPROVED)

    def test_cancel_racing_reject_has_one_winner_and_one_rejection_maximum(self):
        receipt = self.receipt_for_review("cancel-reject-race.png")
        stale_appointment = Appointment.objects.get(pk=self.appointment.pk)
        barrier = Barrier(2)

        def cancel():
            try:
                return self.parallel_call(
                    barrier,
                    lambda: cancel_appointment(
                        stale_appointment,
                        by_user=self.customer,
                    ),
                )
            except CancelValidationError:
                return None

        def reject():
            try:
                return self.parallel_call(
                    barrier,
                    lambda: review_receipt(
                        receipt_id=receipt.pk,
                        business_id=self.business.pk,
                        user=self.reviewer,
                        approve=False,
                        reason="Amount is short",
                    ),
                )
            except ValidationError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            cancel_future = executor.submit(cancel)
            reject_future = executor.submit(reject)
            cancel_result = cancel_future.result(timeout=20)
            reject_result = reject_future.result(timeout=20)

        self.assertEqual(
            sum(result is not None for result in (cancel_result, reject_result)),
            1,
        )
        self.appointment.refresh_from_db()
        receipt.refresh_from_db()
        self.assertLessEqual(self.appointment.receipt_reject_count, 1)
        if cancel_result is not None:
            self.assertEqual(self.appointment.status, Appointment.Status.CANCELLED)
            self.assertEqual(receipt.status, Receipt.Status.CANCELLED)
        else:
            self.assertEqual(
                self.appointment.status,
                Appointment.Status.AWAITING_REUPLOAD,
            )
            self.assertEqual(receipt.status, Receipt.Status.REJECTED)
            self.assertEqual(self.appointment.receipt_reject_count, 1)

    def test_review_is_forbidden_after_membership_deactivation(self):
        receipt = self.receipt_for_review("membership-review.png")
        self.membership.is_active = False
        self.membership.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            review_receipt(
                receipt_id=receipt.pk,
                business_id=self.business.pk,
                user=self.reviewer,
                approve=True,
                verified_amount=10000,
            )

    def test_expiry_sweep_waits_for_lock_and_rechecks_updated_deadline(self):
        receipt = self.receipt_for_review("expiry-lock-race.png")
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        observed_lock = self.sweep_while_updating_locked_appointment(
            review_deadline_at=timezone.now() + timedelta(hours=1)
        )

        self.assertTrue(observed_lock)
        self.appointment.refresh_from_db()
        receipt.refresh_from_db()
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )
        self.assertEqual(receipt.status, Receipt.Status.PENDING_REVIEW)

    def test_expiry_sweep_rechecks_business_after_lock_wait(self):
        receipt = self.receipt_for_review("expiry-business-race.png")
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        other_business = Business.objects.create(
            name="Other race business",
            slug="other-expiry-race-business",
            city="Tehran",
        )

        observed_lock = self.sweep_while_updating_locked_appointment(
            business=other_business
        )

        self.assertTrue(observed_lock)
        self.appointment.refresh_from_db()
        receipt.refresh_from_db()
        self.assertEqual(self.appointment.business_id, other_business.pk)
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )
        self.assertEqual(receipt.status, Receipt.Status.PENDING_REVIEW)

    def test_expiry_sweep_rechecks_status_after_lock_wait(self):
        receipt = self.receipt_for_review("expiry-status-race.png")
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])

        observed_lock = self.sweep_while_updating_locked_appointment(
            status=Appointment.Status.CONFIRMED
        )

        self.assertTrue(observed_lock)
        self.appointment.refresh_from_db()
        receipt.refresh_from_db()
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.CONFIRMED,
        )
        self.assertEqual(receipt.status, Receipt.Status.PENDING_REVIEW)
