from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from businesses.models import Business, BusinessImage
from businesses.serializers import (
    PublicBusinessCardSerializer,
    PublicBusinessPageSerializer,
)
from catalog.models import Provider, Service, ServiceAddon
from drf_spectacular.utils import extend_schema


class PublicBusinessListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicBusinessCardSerializer

    def get_queryset(self):
        queryset = Business.objects.filter(is_active=True)
        city = self.request.query_params.get("city")
        province = self.request.query_params.get("province")
        category = self.request.query_params.get("category")
        search = self.request.query_params.get("search")
        if city:
            queryset = queryset.filter(city=city)
        if province:
            queryset = queryset.filter(province=province)
        if category:
            queryset = queryset.filter(category=category)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(short_description__icontains=search)
            )
        return queryset.order_by("-created_at")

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
