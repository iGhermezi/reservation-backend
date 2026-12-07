from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Provider, Service
from scheduling.serializers.free_slots import FreeSlotsQuerySerializer
from scheduling.services.free_slots import get_free_slots


class FreeSlotsView(APIView):
    def get(self, request):
        serializer = FreeSlotsQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        try:
            provider = Provider.objects.get(id=serializer.validated_data["provider"])
            service = Service.objects.get(id=serializer.validated_data["service"])
        except (Provider.DoesNotExist, Service.DoesNotExist):
            return Response(
                {"detail": "ارائه‌دهنده یا خدمت پیدا نشد", "code": "not_found"},
                status=400,
            )
        if (
            not provider.business.is_active
            or not service.business.is_active
            or provider.business_id != service.business_id
            or not provider.is_active
            or not service.is_active
            or not service.providers.filter(pk=provider.pk).exists()
        ):
            return Response(
                {
                    "detail": "ارائه‌دهنده یا خدمت برای رزرو فعال نیست",
                    "code": "validation_error",
                },
                status=400,
            )
        try:
            slots = get_free_slots(
                provider,
                service,
                serializer.validated_data["date"],
                duration_minutes=serializer.validated_data.get("duration_minutes"),
            )
        except ValueError as e:
            return Response(
                {"detail": str(e), "code": "validation_error"},
                status=400,
            )
        return Response({"slots": [s.strftime("%H:%M") for s in slots]})