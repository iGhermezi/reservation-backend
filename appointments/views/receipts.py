from mimetypes import guess_type

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from appointments.models import Appointment, Receipt
from appointments.serializers.receipt import (
    ReceiptReviewSerializer,
    ReceiptSerializer,
    ReceiptUploadSerializer,
)
from appointments.services.receipts import (
    expire_overdue_receipts,
    review_receipt,
    upload_receipt,
)
from businesses.models import Membership
from businesses.permissions import BusinessPermission


class ReceiptReviewPermission(BusinessPermission):
    required_permission = "receipts.review"


class CustomerReceiptUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, public_id):
        serializer = ReceiptUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        receipt = upload_receipt(
            public_id=public_id,
            user=request.user,
            image=serializer.validated_data["file"],
        )
        return Response(
            ReceiptSerializer(
                receipt,
                context={"request": request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class BusinessReceiptListView(APIView):
    permission_classes = [IsAuthenticated, ReceiptReviewPermission]

    def get(self, request, business_pk):
        expire_overdue_receipts(business_pk)
        receipts = (
            Receipt.objects.filter(
                appointment__business_id=business_pk,
                appointment__status=Appointment.Status.PENDING_REVIEW,
                status=Receipt.Status.PENDING_REVIEW,
            )
            .select_related("appointment", "uploader", "reviewer")
            .order_by("uploaded_at")
        )
        return Response(
            ReceiptSerializer(
                receipts,
                many=True,
                context={"request": request},
            ).data
        )


class BusinessReceiptReviewView(APIView):
    permission_classes = [IsAuthenticated, ReceiptReviewPermission]

    def post(self, request, business_pk, receipt_pk, action):
        reason = ""
        if action == "reject":
            serializer = ReceiptReviewSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            reason = serializer.validated_data["reason"]
        elif action != "approve":
            return Response(status=status.HTTP_404_NOT_FOUND)

        receipt = review_receipt(
            receipt_id=receipt_pk,
            business_id=business_pk,
            user=request.user,
            approve=action == "approve",
            reason=reason,
        )
        return Response(
            ReceiptSerializer(
                receipt,
                context={"request": request},
            ).data
        )


class ReceiptImageView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, receipt_pk):
        receipt = get_object_or_404(
            Receipt.objects.select_related("appointment"),
            pk=receipt_pk,
        )
        appointment = receipt.appointment
        if appointment.customer_id != request.user.pk:
            membership = Membership.objects.filter(
                user=request.user,
                business_id=appointment.business_id,
                is_active=True,
            ).first()
            if membership is None or not membership.has_permission("receipts.review"):
                raise PermissionDenied("You may not view this receipt.")

        content_type = guess_type(receipt.file.name)[0] or "application/octet-stream"
        return FileResponse(
            receipt.file.open("rb"),
            content_type=content_type,
        )
