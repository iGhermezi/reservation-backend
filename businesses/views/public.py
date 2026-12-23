from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from businesses.models import Business, BusinessImage
from businesses.serializers import PublicBusinessPageSerializer
from catalog.models import Provider, Service, ServiceAddon
from drf_spectacular.utils import extend_schema

class PublicBusinessPageView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=PublicBusinessPageSerializer)
    def get(self, request, slug):
        active_service_queryset = (
            Service.objects.filter(is_active=True)
            .prefetch_related(
                Prefetch(
                    "providers",
                    queryset=Provider.objects.filter(is_active=True),
                    to_attr="active_providers",
                ),
                "custom_fields",
                Prefetch(
                    "addons",
                    queryset=ServiceAddon.objects.filter(is_active=True),
                    to_attr="active_addons",
                ),
            )
        )
        business = get_object_or_404(
            Business.objects.filter(is_active=True)
            .prefetch_related(
                Prefetch(
                    "services",
                    queryset=active_service_queryset,
                    to_attr="active_services",
                ),
                Prefetch(
                    "providers",
                    queryset=Provider.objects.filter(is_active=True),
                    to_attr="active_providers",
                ),
                Prefetch(
                    "gallery_images",
                    queryset=BusinessImage.objects.order_by("sort_order", "id"),
                ),
            ),
            slug=slug,
        )
        data = {
            "business": business,
            "services": business.active_services,
            "providers": business.active_providers,
        }
        return Response(
            PublicBusinessPageSerializer(
                data,
                context={"request": request},
            ).data
        )
