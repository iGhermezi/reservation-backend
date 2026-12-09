from datetime import datetime, time, timedelta
from io import BytesIO
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from accounts.models import User
from appointments.models import Appointment, Receipt
from businesses.models import Business, Membership
from catalog.models import Provider, Service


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

    def make_held_appointment(self, customer):
        start = timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=7), time(10))
        )
        return Appointment.objects.create(
            business=self.business,
            customer=customer,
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

        response = self.client.post(self.review_url(receipt_id, "approve"))

        self.assertEqual(response.status_code, 200)
        self.appointment.refresh_from_db()
        receipt = Receipt.objects.get(pk=receipt_id)
        self.assertEqual(self.appointment.status, Appointment.Status.CONFIRMED)
        self.assertEqual(receipt.status, Receipt.Status.APPROVED)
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
            f"{receipt_id}/approve/"
        )

        self.assertEqual(response.status_code, 403)

    def test_unrelated_user_cannot_view_receipt_image(self):
        receipt_id = self.upload().data["id"]
        self.client.force_authenticate(self.other_customer)

        response = self.client.get(
            f"/api/v1/receipts/{receipt_id}/image/"
        )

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
