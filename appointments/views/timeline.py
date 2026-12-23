from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema

from appointments.models import Appointment
from appointments.services.expire_hold import expire_hold_if_needed
from appointments.serializers.timeline import AppointmentLogSerializer


class AppointmentTimelineView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            status.HTTP_200_OK: AppointmentLogSerializer(many=True),
            status.HTTP_404_NOT_FOUND: OpenApiResponse(
                description="Appointment not found."
            ),
        },
    )
    def get(self, request, public_id):
        try:
            appointment = Appointment.objects.get(
                public_id=public_id,
                customer=request.user,
            )
        except Appointment.DoesNotExist:
            return Response(
                {"detail": "نوبت پیدا نشد", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        expire_hold_if_needed(appointment)
        logs = appointment.logs.select_related("actor").order_by("created_at")
        return Response(AppointmentLogSerializer(logs, many=True).data)
