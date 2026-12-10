from mimetypes import guess_type

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    PolymorphicProxySerializer,
    extend_schema,
)

from appointments.models import Appointment, Receipt
from appointments.serializers.receipt import (
    ReceiptApprovalSerializer,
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

    @extend_schema(
        request={
            "multipart/form-data": {
                "type": "object",
                "properties": {
                    "file": {
                        "type": "string",
                        "format": "binary",
                    }
                },
                "required": ["file"],
            }
        },
        responses={status.HTTP_201_CREATED: ReceiptSerializer},
    )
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

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="status",
                type=str,
                location=OpenApiParameter.QUERY,
                enum=[value for value, _label in Receipt.Status.choices] + ["all"],
                description="Defaults to pending_review.",
            )
        ],
        responses={
            status.HTTP_200_OK: ReceiptSerializer(many=True),
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Invalid status filter."
            ),
            status.HTTP_403_FORBIDDEN: OpenApiResponse(
                description="Receipt review permission required."
            ),
        },
    )
    def get(self, request, business_pk):
        expire_overdue_receipts(business_pk)
        requested_status = request.query_params.get(
            "status",
            Receipt.Status.PENDING_REVIEW,
        )
        valid_statuses = {value for value, _label in Receipt.Status.choices}
        if requested_status not in valid_statuses and requested_status != "all":
            raise ValidationError({"status": "Invalid receipt status."})
        receipts = Receipt.objects.filter(
            appointment__business_id=business_pk,
        )
        if requested_status != "all":
            receipts = receipts.filter(status=requested_status)
        if requested_status == Receipt.Status.PENDING_REVIEW:
            receipts = receipts.filter(
                appointment__status=Appointment.Status.PENDING_REVIEW
            )
        receipts = receipts.select_related(
            "appointment", "uploader", "reviewer"
        ).order_by("uploaded_at")
        return Response(
            ReceiptSerializer(
                receipts,
                many=True,
                context={"request": request},
            ).data
        )


class BusinessReceiptReviewView(APIView):
    permission_classes = [IsAuthenticated, ReceiptReviewPermission]

    @extend_schema(
        request=PolymorphicProxySerializer(
            component_name="ReceiptReviewRequest",
            serializers=[ReceiptApprovalSerializer, ReceiptReviewSerializer],
            resource_type_field_name=None,
        ),
        responses={
            status.HTTP_200_OK: ReceiptSerializer,
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Receipt cannot be reviewed or request data is invalid."
            ),
            status.HTTP_403_FORBIDDEN: OpenApiResponse(
                description="Receipt review permission required."
            ),
            status.HTTP_404_NOT_FOUND: OpenApiResponse(
                description="Receipt not found."
            ),
        },
    )
    def post(self, request, business_pk, receipt_pk, action):
        receipt_reference = (
            Receipt.objects.select_related("appointment")
            .filter(
                pk=receipt_pk,
                appointment__business_id=business_pk,
            )
            .first()
        )
        if receipt_reference is None:
            raise NotFound("Receipt not found.")
        reason = ""
        if action == "reject":
            serializer = ReceiptReviewSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            reason = serializer.validated_data["reason"]
            verified_amount = None
        elif action == "approve":
            serializer = ReceiptApprovalSerializer(
                data=request.data,
                context={"appointment": receipt_reference.appointment},
            )
            serializer.is_valid(raise_exception=True)
            verified_amount = serializer.validated_data["verified_amount"]
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)

        receipt = review_receipt(
            receipt_id=receipt_pk,
            business_id=business_pk,
            user=request.user,
            approve=action == "approve",
            reason=reason,
            verified_amount=verified_amount,
        )
        return Response(
            ReceiptSerializer(
                receipt,
                context={"request": request},
            ).data
        )


class ReceiptImageView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            (status.HTTP_200_OK, "image/jpeg"): OpenApiTypes.BINARY,
            (status.HTTP_200_OK, "image/png"): OpenApiTypes.BINARY,
            status.HTTP_403_FORBIDDEN: OpenApiResponse(
                description="Receipt image permission required."
            ),
            status.HTTP_404_NOT_FOUND: OpenApiResponse(
                description="Receipt or image not found."
            ),
        },
    )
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
            if membership is None:
                raise NotFound("Receipt not found.")
            if not membership.has_permission("receipts.review"):
                raise PermissionDenied("You may not view this receipt.")

        content_type = guess_type(receipt.file.name)[0] or "application/octet-stream"
        try:
            file_handle = receipt.file.open("rb")
        except (FileNotFoundError, OSError) as exc:
            raise NotFound("Receipt image not found.") from exc
        return FileResponse(file_handle, content_type=content_type)


class CustomerReceiptListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            status.HTTP_200_OK: ReceiptSerializer(many=True),
            status.HTTP_403_FORBIDDEN: OpenApiResponse(
                description="Appointment belongs to another customer."
            ),
            status.HTTP_404_NOT_FOUND: OpenApiResponse(
                description="Appointment not found."
            ),
        },
    )
    def get(self, request, public_id):
        """List own receipts.

        This GET can expire another customer's overdue appointment in the same business.
        """
        appointment = get_object_or_404(
            Appointment.objects.only("id", "customer_id", "business_id"),
            public_id=public_id,
        )
        if appointment.customer_id != request.user.pk:
            raise PermissionDenied("You do not own this appointment.")
        expire_overdue_receipts(appointment.business_id)
        receipts = Receipt.objects.filter(
            appointment_id=appointment.pk,
        ).order_by("uploaded_at")
        return Response(
            ReceiptSerializer(
                receipts,
                many=True,
                context={"request": request},
            ).data
        )
