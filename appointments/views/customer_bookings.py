from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

from appointments.models import Appointment
from appointments.serializers.customer_booking import CustomerBookingSerializer


class CustomerBookingListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CustomerBookingSerializer

    def get_queryset(self):
        return (
            Appointment.objects.filter(customer=self.request.user)
            .select_related("business", "service", "provider")
            .order_by("-start_at")
        )


class CustomerBookingDetailView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CustomerBookingSerializer
    lookup_field = "public_id"
    lookup_url_kwarg = "public_id"

    def get_queryset(self):
        return (
            Appointment.objects.filter(customer=self.request.user)
            .select_related("business", "service", "provider")
        )
