from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from io import BytesIO
from threading import Barrier
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import close_old_connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.exceptions import ValidationError

from accounts.models import User
from appointments.models import Appointment, Receipt
from appointments.services.receipts import review_receipt, upload_receipt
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
