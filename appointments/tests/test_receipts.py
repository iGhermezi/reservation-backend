from datetime import datetime, time, timedelta
from io import BytesIO
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment, AppointmentLog, Receipt
from appointments.serializers.receipt import ReceiptApprovalSerializer
from appointments.services.receipts import review_receipt
from appointments.services.reschedule_booking import reschedule_appointment
from businesses.models import Business, Membership
from catalog.models import Provider, Service, WorkingHour


class ReceiptFlowTests(APITestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.media_override = override_settings(
            MEDIA_ROOT=self.media_directory.name
        )
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.customer = User.objects.create_user(
            "+989120000401",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.other_customer = User.objects.create_user(
            "+989120000402",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.owner = User.objects.create_user(
            "+989120000403",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.reviewer = User.objects.create_user(
            "+989120000404",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.no_permission_staff = User.objects.create_user(
            "+989120000405",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Receipt business",
            slug="receipt-flow-business",
            city="Tehran",
        )
        self.owner_membership = Membership.objects.create(
            user=self.owner,
            business=self.business,
            role=Membership.Role.OWNER,
        )
        self.reviewer_membership = Membership.objects.create(
            user=self.reviewer,
            business=self.business,
            role=Membership.Role.STAFF,
            permissions=["receipts.review"],
        )
        Membership.objects.create(
            user=self.no_permission_staff,
            business=self.business,
            role=Membership.Role.STAFF,
            permissions=[],
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Receipt provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Receipt service",
            price=50000,
            duration_minutes=30,
        )
        self.service.providers.add(self.provider)
        self.appointment = self.make_held_appointment(self.customer)

    def make_held_appointment(
        self,
        customer,
        *,
        business=None,
        provider=None,
        service=None,
        start=None,
        status=Appointment.Status.HELD,
    ):
        business = business or self.business
        provider = provider or self.provider
        service = service or self.service
        start = start or timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=7), time(10))
        )
        return Appointment.objects.create(
            business=business,
            customer=customer,
            provider=provider,
            service=service,
            start_at=start,
            end_at=start + timedelta(minutes=30),
            duration_minutes=30,
            price_final=50000,
            deposit_amount=10000,
            status=status,
            occupies_until=(
                timezone.now() + timedelta(minutes=10)
                if status == Appointment.Status.HELD
                else None
            ),
        )

    def png_upload(self, name="receipt.png"):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(image_buffer, format="PNG")
        return SimpleUploadedFile(
            name,
            image_buffer.getvalue(),
            content_type="image/png",
        )

    def large_png_upload(self):
        image_buffer = BytesIO()
        Image.effect_noise((2500, 2500), 100).convert("RGB").save(
            image_buffer,
            format="PNG",
        )
        content = image_buffer.getvalue()
        self.assertGreater(len(content), 5 * 1024 * 1024)
        return SimpleUploadedFile(
            "large.png",
            content,
            content_type="image/png",
        )

    def boundary_png_upload(self):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(
            image_buffer,
            format="PNG",
        )
        content = image_buffer.getvalue()
        content += b"\0" * (5 * 1024 * 1024 - len(content))
        return SimpleUploadedFile(
            "boundary.png",
            content,
            content_type="image/png",
        )

    def jpeg_upload(self):
        image_buffer = BytesIO()
        Image.new("RGB", (8, 8), color="blue").save(
            image_buffer,
            format="JPEG",
        )
        return SimpleUploadedFile(
            "receipt.jpg",
            image_buffer.getvalue(),
            content_type="image/jpeg",
        )

    def upload(self, customer=None, appointment=None):
        customer = customer or self.customer
        appointment = appointment or self.appointment
        self.client.force_authenticate(customer)
        return self.client.post(
            f"/api/v1/bookings/{appointment.public_id}/receipt/",
            {"file": self.png_upload()},
            format="multipart",
        )

    def review_url(self, receipt_id, action):
        return (
            f"/api/v1/businesses/{self.business.pk}/receipts/"
            f"{receipt_id}/{action}/"
        )

    def test_customer_uploads_receipt_for_own_held_appointment(self):
        before_upload = timezone.now()

        response = self.upload()

        self.assertEqual(response.status_code, 201)
        self.appointment.refresh_from_db()
        receipt = Receipt.objects.get(appointment=self.appointment)
        self.assertEqual(self.appointment.status, Appointment.Status.PENDING_REVIEW)
        self.assertEqual(receipt.uploader, self.customer)
        self.assertEqual(receipt.status, Receipt.Status.PENDING_REVIEW)
        self.assertGreaterEqual(
            self.appointment.review_deadline_at,
            before_upload + timedelta(hours=12) - timedelta(seconds=2),
        )
        self.assertLessEqual(
            self.appointment.review_deadline_at,
            timezone.now() + timedelta(hours=12),
        )
        self.assertIsNone(self.appointment.occupies_until)

    def test_upload_rejects_an_expired_held_appointment(self):
        self.appointment.occupies_until = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["occupies_until"])

        response = self.upload()

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Receipt.objects.filter(appointment=self.appointment).exists())

    def test_upload_rejects_appointments_outside_uploadable_states(self):
        self.appointment.status = Appointment.Status.CONFIRMED
        self.appointment.occupies_until = None
        self.appointment.save(update_fields=["status", "occupies_until"])

        response = self.upload()

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Receipt.objects.filter(appointment=self.appointment).exists())

    def test_customer_cannot_upload_receipt_for_another_customers_appointment(self):
        foreign_appointment = self.make_held_appointment(self.other_customer)

        response = self.upload(
            customer=self.customer,
            appointment=foreign_appointment,
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Receipt.objects.filter(appointment=foreign_appointment).exists())

    def test_business_approves_pending_receipt_and_confirms_appointment(self):
        upload_response = self.upload()
        receipt_id = upload_response.data["id"]
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(receipt_id, "approve"),
            {"verified_amount": 10000},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.appointment.refresh_from_db()
        receipt = Receipt.objects.get(pk=receipt_id)
        self.assertEqual(self.appointment.status, Appointment.Status.CONFIRMED)
        self.assertEqual(receipt.status, Receipt.Status.APPROVED)
        self.assertEqual(receipt.verified_amount, 10000)
        self.assertEqual(receipt.reviewer, self.owner_membership)
        self.assertIsNotNone(receipt.reviewed_at)

    def test_business_rejects_receipt_with_reason_and_counts_rejection(self):
        upload_response = self.upload()
        receipt_id = upload_response.data["id"]
        self.client.force_authenticate(self.reviewer)

        response = self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Image is unreadable"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.appointment.refresh_from_db()
        receipt = Receipt.objects.get(pk=receipt_id)
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.AWAITING_REUPLOAD,
        )
        self.assertEqual(self.appointment.receipt_reject_count, 1)
        self.assertEqual(receipt.status, Receipt.Status.REJECTED)
        self.assertEqual(receipt.rejection_reason, "Image is unreadable")

    def test_customer_reupload_creates_new_receipt_and_preserves_rejected_history(self):
        first_upload = self.upload()
        old_receipt_id = first_upload.data["id"]
        self.client.force_authenticate(self.reviewer)
        rejection = self.client.post(
            self.review_url(old_receipt_id, "reject"),
            {"reason": "Please upload a clearer image."},
            format="json",
        )
        self.assertEqual(rejection.status_code, 200)

        self.client.force_authenticate(self.customer)
        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
            {"file": self.png_upload("reupload.png")},
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.data["id"], old_receipt_id)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.PENDING_REVIEW)
        self.assertEqual(
            Receipt.objects.filter(appointment=self.appointment).count(),
            2,
        )
        self.assertEqual(
            Receipt.objects.get(pk=old_receipt_id).status,
            Receipt.Status.REJECTED,
        )

    def test_staff_without_receipt_permission_cannot_approve(self):
        response = self.upload()
        receipt_id = response.data["id"]
        self.client.force_authenticate(self.no_permission_staff)

        response = self.client.post(self.review_url(receipt_id, "approve"))

        self.assertEqual(response.status_code, 403)

    def test_staff_without_receipt_permission_cannot_reject(self):
        response = self.upload()
        receipt_id = response.data["id"]
        self.client.force_authenticate(self.no_permission_staff)

        response = self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Not accepted"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_non_image_upload_is_rejected(self):
        self.client.force_authenticate(self.customer)
        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
            {
                "file": SimpleUploadedFile(
                    "not-an-image.txt",
                    b"this is not an image",
                    content_type="text/plain",
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.HELD)
        self.assertFalse(Receipt.objects.filter(appointment=self.appointment).exists())

    def test_receipt_over_five_megabytes_is_rejected(self):
        self.client.force_authenticate(self.customer)
        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
            {"file": self.large_png_upload()},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Receipt.objects.filter(appointment=self.appointment).exists())

    def test_business_receipt_list_is_scoped_and_excludes_other_business(self):
        self.upload()
        other_business = Business.objects.create(
            name="Other receipt business",
            slug="other-receipt-business",
            city="Tehran",
        )
        other_provider = Provider.objects.create(
            business=other_business,
            display_name="Other receipt provider",
        )
        other_service = Service.objects.create(
            business=other_business,
            name="Other receipt service",
            price=50000,
            duration_minutes=30,
        )
        other_service.providers.add(other_provider)
        other_appointment = self.make_held_appointment(
            self.customer,
            business=other_business,
            provider=other_provider,
            service=other_service,
        )
        self.upload(appointment=other_appointment)
        self.client.force_authenticate(self.owner)

        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/receipts/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["status"],
            Receipt.Status.PENDING_REVIEW,
        )

    def test_other_business_member_cannot_review_receipt(self):
        receipt_id = self.upload().data["id"]
        other_business = Business.objects.create(
            name="Other receipt business",
            slug="other-receipt-business",
            city="Tehran",
        )
        other_member = User.objects.create_user(
            "+989120000406",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        Membership.objects.create(
            user=other_member,
            business=other_business,
            role=Membership.Role.STAFF,
            permissions=["receipts.review"],
        )
        self.client.force_authenticate(other_member)

        response = self.client.post(
            f"/api/v1/businesses/{other_business.pk}/receipts/"
            f"{receipt_id}/approve/",
            {"verified_amount": 10000},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    def test_unrelated_user_cannot_view_receipt_image(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.other_customer)

        response = self.client.get(
            f"/api/v1/receipts/{receipt_id}/image/"
        )

        self.assertEqual(response.status_code, 404)

    def test_staff_without_receipt_permission_cannot_list_receipts(self):
        self.upload()
        self.client.force_authenticate(self.no_permission_staff)

        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/receipts/"
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_without_receipt_permission_cannot_view_receipt_image(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.no_permission_staff)

        response = self.client.get(f"/api/v1/receipts/{receipt_id}/image/")

        self.assertEqual(response.status_code, 403)

    def test_review_without_rejection_reason_is_rejected(self):
        upload_response = self.upload()
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(upload_response.data["id"], "reject"),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )

    def test_third_rejection_expires_appointment_and_releases_hold(self):
        last_receipt_id = None
        for rejection_number in range(3):
            if rejection_number:
                self.client.force_authenticate(self.customer)
                response = self.client.post(
                    f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
                    {"file": self.png_upload(f"receipt-{rejection_number}.png")},
                    format="multipart",
                )
                self.assertEqual(response.status_code, 201)
                receipt_id = response.data["id"]
            else:
                receipt_id = self.upload().data["id"]
            last_receipt_id = receipt_id

            self.client.force_authenticate(self.reviewer)
            response = self.client.post(
                self.review_url(receipt_id, "reject"),
                {"reason": f"Rejected {rejection_number + 1}"},
                format="json",
            )
            self.assertEqual(response.status_code, 200)

        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.receipt_reject_count, 3)
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)
        self.assertIsNone(self.appointment.occupies_until)
        self.assertEqual(
            Receipt.objects.get(pk=last_receipt_id).status,
            Receipt.Status.REJECTED,
        )
        self.client.force_authenticate(self.customer)
        timeline = self.client.get(
            f"/api/v1/bookings/{self.appointment.public_id}/timeline/"
        )
        actions = [entry["action"] for entry in timeline.data]
        self.assertIn(AppointmentLog.Action.RECEIPT_REJECTED, actions)
        self.assertNotIn(AppointmentLog.Action.RECEIPT_EXPIRED, actions)

    def test_jpeg_receipt_upload_is_accepted(self):
        self.client.force_authenticate(self.customer)

        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
            {"file": self.jpeg_upload()},
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)

    def test_receipt_at_five_megabyte_limit_is_accepted(self):
        self.client.force_authenticate(self.customer)

        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
            {"file": self.boundary_png_upload()},
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)

    def test_approval_requires_verified_amount(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(receipt_id, "approve"),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )

    def test_approval_amount_equal_to_deposit_is_accepted(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(receipt_id, "approve"),
            {"verified_amount": 10000},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["verified_amount"], 10000)

    def test_approval_amount_above_deposit_is_accepted(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(receipt_id, "approve"),
            {"verified_amount": 12000},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["verified_amount"], 12000)

    def test_approval_amount_below_deposit_is_rejected_without_state_change(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(receipt_id, "approve"),
            {"verified_amount": 9999},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        receipt = Receipt.objects.get(pk=receipt_id)
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )
        self.assertEqual(receipt.status, Receipt.Status.PENDING_REVIEW)

    def test_approval_service_rejects_amount_below_deposit(self):
        receipt_id = self.upload().data["id"]

        with self.assertRaises(DRFValidationError):
            review_receipt(
                receipt_id=receipt_id,
                business_id=self.business.pk,
                user=self.owner,
                approve=True,
                verified_amount=9999,
            )

        self.appointment.refresh_from_db()
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )

    def test_approval_serializer_rejects_amount_below_deposit(self):
        serializer = ReceiptApprovalSerializer(
            data={"verified_amount": 9999},
            context={"appointment": self.appointment},
        )

        self.assertFalse(serializer.is_valid())

    def test_reupload_does_not_extend_review_deadline(self):
        receipt_id = self.upload().data["id"]
        self.appointment.refresh_from_db()
        first_deadline = self.appointment.review_deadline_at
        self.client.force_authenticate(self.reviewer)
        self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Unreadable"},
            format="json",
        )
        self.client.force_authenticate(self.customer)

        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
            {"file": self.png_upload("reupload.png")},
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.review_deadline_at, first_deadline)

    def test_awaiting_reupload_expires_on_receipt_list_after_deadline(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.reviewer)
        self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Unreadable"},
            format="json",
        )
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        self.client.force_authenticate(self.owner)

        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/receipts/"
        )

        self.assertEqual(response.status_code, 200)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)
        self.assertIsNone(self.appointment.occupies_until)

    def test_reupload_after_review_deadline_is_rejected_and_expires_appointment(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.reviewer)
        self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Unreadable"},
            format="json",
        )
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        self.client.force_authenticate(self.customer)

        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/receipt/",
            {"file": self.png_upload("late-reupload.png")},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)

    def test_receipt_upload_after_appointment_start_is_rejected(self):
        self.appointment.start_at = timezone.now() - timedelta(seconds=1)
        self.appointment.end_at = timezone.now() + timedelta(minutes=29)
        self.appointment.save(update_fields=["start_at", "end_at"])

        response = self.upload()

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)

    def test_receipt_review_after_appointment_start_is_rejected(self):
        receipt_id = self.upload().data["id"]
        self.appointment.start_at = timezone.now() - timedelta(seconds=1)
        self.appointment.end_at = timezone.now() + timedelta(minutes=29)
        self.appointment.save(update_fields=["start_at", "end_at"])
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(receipt_id, "approve"),
            {"verified_amount": 10000},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.EXPIRED,
        )

    def test_receipt_rejection_after_appointment_start_is_rejected(self):
        receipt_id = self.upload().data["id"]
        self.appointment.start_at = timezone.now() - timedelta(seconds=1)
        self.appointment.end_at = timezone.now() + timedelta(minutes=29)
        self.appointment.save(update_fields=["start_at", "end_at"])
        self.client.force_authenticate(self.reviewer)

        response = self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Too late"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.EXPIRED,
        )

    def test_review_deadline_is_capped_at_appointment_start(self):
        self.appointment.start_at = timezone.now() + timedelta(hours=2)
        self.appointment.end_at = self.appointment.start_at + timedelta(minutes=30)
        self.appointment.save(update_fields=["start_at", "end_at"])

        response = self.upload()

        self.assertEqual(response.status_code, 201)
        self.appointment.refresh_from_db()
        self.assertEqual(
            self.appointment.review_deadline_at,
            self.appointment.start_at,
        )

    def test_cancel_marks_pending_receipt_cancelled(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.customer)

        response = self.client.post(
            f"/api/v1/bookings/{self.appointment.public_id}/cancel/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.CANCELLED,
        )
        receipt = Receipt.objects.get(pk=receipt_id)
        self.assertIsNone(receipt.reviewed_at)
        self.assertIsNone(receipt.reviewer)

    def test_expiring_appointment_marks_pending_receipt_expired(self):
        receipt_id = self.upload().data["id"]
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        self.client.force_authenticate(self.owner)

        self.client.get(f"/api/v1/businesses/{self.business.pk}/receipts/")

        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.EXPIRED,
        )

    def test_customer_can_view_receipt_history_and_rejection_reason(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.reviewer)
        self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Please upload a clearer image."},
            format="json",
        )
        self.client.force_authenticate(self.customer)

        response = self.client.get(
            f"/api/v1/bookings/{self.appointment.public_id}/receipts/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["status"], Receipt.Status.REJECTED)
        self.assertEqual(
            response.data[0]["rejection_reason"],
            "Please upload a clearer image.",
        )

    def test_another_customer_cannot_view_receipt_history(self):
        self.client.force_authenticate(self.other_customer)

        response = self.client.get(
            f"/api/v1/bookings/{self.appointment.public_id}/receipts/"
        )

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_cannot_view_receipt_history(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            f"/api/v1/bookings/{self.appointment.public_id}/receipts/"
        )

        self.assertEqual(response.status_code, 401)

    def test_receipt_history_owner_gets_success(self):
        self.client.force_authenticate(self.customer)

        response = self.client.get(
            f"/api/v1/bookings/{self.appointment.public_id}/receipts/"
        )

        self.assertEqual(response.status_code, 200)

    def test_customer_receipt_history_lazily_expires_overdue_receipt(self):
        receipt_id = self.upload().data["id"]
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        self.client.force_authenticate(self.customer)

        response = self.client.get(
            f"/api/v1/bookings/{self.appointment.public_id}/receipts/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["status"], Receipt.Status.EXPIRED)
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.EXPIRED,
        )

    def test_business_can_filter_receipt_history_by_status(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.reviewer)
        self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Unreadable"},
            format="json",
        )
        self.client.force_authenticate(self.owner)

        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/receipts/"
            "?status=rejected"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["status"], Receipt.Status.REJECTED)

    def test_business_receipt_list_rejects_invalid_status_filter(self):
        self.client.force_authenticate(self.owner)

        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/receipts/?status=unknown"
        )

        self.assertEqual(response.status_code, 400)

    def test_review_is_forbidden_after_membership_is_deactivated(self):
        receipt_id = self.upload().data["id"]
        self.reviewer_membership.is_active = False
        self.reviewer_membership.save(update_fields=["is_active"])
        self.client.force_authenticate(self.reviewer)

        response = self.client.post(
            self.review_url(receipt_id, "reject"),
            {"reason": "Not accepted"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.PENDING_REVIEW,
        )

    def test_receipt_events_are_written_to_appointment_timeline(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.owner)
        self.client.post(
            self.review_url(receipt_id, "approve"),
            {"verified_amount": 10000},
            format="json",
        )
        self.client.force_authenticate(self.customer)

        response = self.client.get(
            f"/api/v1/bookings/{self.appointment.public_id}/timeline/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [entry["action"] for entry in response.data],
            [
                AppointmentLog.Action.RECEIPT_UPLOADED,
                AppointmentLog.Action.RECEIPT_APPROVED,
            ],
        )

    def test_missing_receipt_image_returns_404(self):
        receipt_id = self.upload().data["id"]
        receipt = Receipt.objects.get(pk=receipt_id)
        receipt.file.storage.delete(receipt.file.name)
        self.client.force_authenticate(self.customer)

        response = self.client.get(f"/api/v1/receipts/{receipt_id}/image/")

        self.assertEqual(response.status_code, 404)

    def test_overdue_receipt_expires_appointment_on_review_list(self):
        upload_response = self.upload()
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        self.client.force_authenticate(self.owner)

        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/receipts/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)
        self.assertTrue(
            Receipt.objects.filter(pk=upload_response.data["id"]).exists()
        )
        self.assertEqual(
            Receipt.objects.get(pk=upload_response.data["id"]).status,
            Receipt.Status.EXPIRED,
        )

    def test_review_attempt_after_deadline_expires_receipt(self):
        receipt_id = self.upload().data["id"]
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(update_fields=["review_deadline_at"])
        self.client.force_authenticate(self.owner)

        response = self.client.post(
            self.review_url(receipt_id, "approve"),
            {"verified_amount": 10000},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.EXPIRED)
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.EXPIRED,
        )

    def test_expiring_one_business_does_not_expire_another_business_receipt(self):
        other_business = Business.objects.create(
            name="Expiry isolation business",
            slug="expiry-isolation-business",
            city="Tehran",
        )
        other_provider = Provider.objects.create(
            business=other_business,
            display_name="Expiry isolation provider",
        )
        other_service = Service.objects.create(
            business=other_business,
            name="Expiry isolation service",
            price=50000,
            duration_minutes=30,
        )
        other_service.providers.add(other_provider)
        other_appointment = self.make_held_appointment(
            self.customer,
            business=other_business,
            provider=other_provider,
            service=other_service,
        )
        self.client.force_authenticate(self.customer)
        response = self.client.post(
            f"/api/v1/bookings/{other_appointment.public_id}/receipt/",
            {"file": self.png_upload("other-business.png")},
            format="multipart",
        )
        receipt_id = response.data["id"]
        other_appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        other_appointment.save(update_fields=["review_deadline_at"])
        self.client.force_authenticate(self.owner)

        self.client.get(f"/api/v1/businesses/{self.business.pk}/receipts/")

        other_appointment.refresh_from_db()
        self.assertEqual(
            other_appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.PENDING_REVIEW,
        )

    def test_receipt_with_unexpired_deadline_is_not_expired_by_list_access(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.owner)

        self.client.get(f"/api/v1/businesses/{self.business.pk}/receipts/")

        self.appointment.refresh_from_db()
        self.assertEqual(
            self.appointment.status,
            Appointment.Status.PENDING_REVIEW,
        )
        self.assertEqual(
            Receipt.objects.get(pk=receipt_id).status,
            Receipt.Status.PENDING_REVIEW,
        )

    def test_expiry_sweep_ignores_confirmed_appointments(self):
        self.appointment.status = Appointment.Status.CONFIRMED
        self.appointment.occupies_until = None
        self.appointment.review_deadline_at = timezone.now() - timedelta(seconds=1)
        self.appointment.save(
            update_fields=["status", "occupies_until", "review_deadline_at"]
        )
        self.client.force_authenticate(self.owner)

        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/receipts/"
        )

        self.assertEqual(response.status_code, 200)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.CONFIRMED)

    def add_working_hour_for(self, start_at, end_at):
        local_start = timezone.localtime(start_at)
        local_end = timezone.localtime(end_at)
        WorkingHour.objects.create(
            provider=self.provider,
            weekday=(local_start.date().weekday() + 2) % 7,
            start_time=local_start.time(),
            end_time=local_end.time(),
        )

    def test_reschedule_caps_review_deadline_at_earlier_new_start(self):
        self.upload()
        self.appointment.refresh_from_db()
        old_deadline = self.appointment.review_deadline_at
        candidate = timezone.localtime(timezone.now() + timedelta(hours=8))
        new_start = candidate.replace(minute=0, second=0, microsecond=0)
        self.add_working_hour_for(new_start, new_start + timedelta(minutes=30))

        updated = reschedule_appointment(
            self.appointment,
            by_user=self.customer,
            new_start_at=new_start,
        )

        self.assertLess(new_start, old_deadline)
        self.assertEqual(updated.review_deadline_at, new_start)

    def test_reschedule_to_later_start_preserves_review_deadline(self):
        self.upload()
        self.appointment.refresh_from_db()
        old_deadline = self.appointment.review_deadline_at
        later_day = timezone.localdate() + timedelta(days=3)
        new_start = timezone.make_aware(
            datetime.combine(later_day, time(10)),
            timezone.get_current_timezone(),
        )
        self.add_working_hour_for(new_start, new_start + timedelta(hours=2))

        updated = reschedule_appointment(
            self.appointment,
            by_user=self.customer,
            new_start_at=new_start,
        )

        self.assertGreater(new_start, old_deadline)
        self.assertEqual(updated.review_deadline_at, old_deadline)
