from datetime import datetime, timedelta

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from appointments.models import Appointment
from appointments.serializers.business_booking import BusinessBookingSerializer
from businesses.permissions import BusinessPermission


class AppointmentViewPermission(BusinessPermission):
    required_permission = "appointments.view"


class BusinessBookingListView(ListAPIView):
    permission_classes = [IsAuthenticated, AppointmentViewPermission]
    serializer_class = BusinessBookingSerializer

    @extend_schema(responses=BusinessBookingSerializer(many=True))
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        queryset = (
            Appointment.objects.filter(business_id=self.kwargs["business_pk"])
            .select_related("service", "provider", "customer")
            .order_by("start_at")
        )

        status = self.request.query_params.get("status")
        if status:
            queryset = queryset.filter(status=status)

        provider = self.request.query_params.get("provider")
        if provider:
            try:
                provider_id = int(provider)
            except (TypeError, ValueError) as exc:
                raise ValidationError({"provider": "Must be an integer."}) from exc
            queryset = queryset.filter(provider_id=provider_id)

        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        tz = timezone.get_default_timezone()
        if date_from:
            try:
                from_date = datetime.strptime(date_from, "%Y-%m-%d").date()
            except (TypeError, ValueError) as exc:
                raise ValidationError({"date_from": "Must be an ISO date."}) from exc
            from_datetime = timezone.make_aware(
                datetime.combine(from_date, datetime.min.time()),
                tz,
            )
            queryset = queryset.filter(start_at__gte=from_datetime)
        if date_to:
            try:
                to_date = datetime.strptime(date_to, "%Y-%m-%d").date()
            except (TypeError, ValueError) as exc:
                raise ValidationError({"date_to": "Must be an ISO date."}) from exc
            to_datetime = timezone.make_aware(
                datetime.combine(to_date + timedelta(days=1), datetime.min.time()),
                tz,
            )
            queryset = queryset.filter(start_at__lt=to_datetime)
        return queryset
