from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from businesses.models import Business, BusinessImage
from businesses.permissions import BusinessPermission
from businesses.serializers import BusinessImageSerializer


MAX_GALLERY_IMAGES = 8


class BusinessPageEditPermission(BusinessPermission):
    required_permission = "page.edit"


class BusinessGalleryView(APIView):
    permission_classes = [IsAuthenticated, BusinessPageEditPermission]

    def get_business(self):
        return get_object_or_404(Business, pk=self.kwargs["business_pk"])

    @extend_schema(responses=BusinessImageSerializer(many=True))
    def get(self, request, business_pk):
        business = self.get_business()
        images = business.gallery_images.all()
        return Response(
            BusinessImageSerializer(
                images,
                many=True,
                context={"request": request},
            ).data
        )

    @extend_schema(
        request=BusinessImageSerializer,
        responses={201: BusinessImageSerializer},
    )
    def post(self, request, business_pk):
        serializer = BusinessImageSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            business = get_object_or_404(
                Business.objects.select_for_update(),
                pk=business_pk,
            )
            if business.gallery_images.count() >= MAX_GALLERY_IMAGES:
                raise ValidationError(
                    {"image": "A business can have at most 8 gallery images."}
                )
            image = serializer.save(business=business)
        return Response(
            BusinessImageSerializer(
                image,
                context={"request": request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class BusinessGalleryImageView(APIView):
    permission_classes = [IsAuthenticated, BusinessPageEditPermission]

    @extend_schema(request=None, responses={204: None})
    def delete(self, request, business_pk, pk):
        with transaction.atomic():
            business = get_object_or_404(
                Business.objects.select_for_update(),
                pk=business_pk,
            )
            image = get_object_or_404(
                BusinessImage.objects.filter(business=business),
                pk=pk,
            )
            storage = image.image.storage
            image_name = image.image.name
            image.delete()
            transaction.on_commit(lambda: storage.delete(image_name))
        return Response(status=status.HTTP_204_NO_CONTENT)
