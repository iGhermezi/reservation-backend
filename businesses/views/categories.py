from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from businesses.categories import BUSINESS_CATEGORIES
from businesses.serializers import BusinessCategorySerializer


class BusinessCategoryListView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=BusinessCategorySerializer(many=True))
    def get(self, request):
        return Response(BUSINESS_CATEGORIES)
