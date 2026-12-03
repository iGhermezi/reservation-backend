from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from businesses.models import Business
from businesses.permissions import BusinessPermission
from catalog.models import Provider
from catalog.serializers.provider import ProviderSerializer


class ManageProvidersPermission(BusinessPermission):
    required_permission = "providers.manage"


class ProviderViewSet(ModelViewSet):
    serializer_class = ProviderSerializer
    permission_classes = [IsAuthenticated, ManageProvidersPermission]

    def get_business(self):
        return get_object_or_404(Business, pk=self.kwargs["business_pk"])

    def get_queryset(self):
        return Provider.objects.filter(business_id=self.kwargs["business_pk"])

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["business"] = self.get_business()
        return context

    def perform_create(self, serializer):
        serializer.save(business=self.get_business())

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])