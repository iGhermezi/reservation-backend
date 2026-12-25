from django.contrib import admin
from django.conf import settings
from django.urls import path
from django.views.static import serve
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from appointments.views.cancel import CancelBookingView
from appointments.views.reschedule import RescheduleBookingView
from appointments.views.appointments import CreateBookingView
from appointments.views.customer_bookings import (
    CustomerBookingDetailView,
    CustomerBookingListView,
)
from appointments.views.business_bookings import BusinessBookingListView
from appointments.views.timeline import AppointmentTimelineView
from appointments.views.receipts import (
    BusinessReceiptListView,
    BusinessReceiptReviewView,
    CustomerReceiptListView,
    CustomerReceiptUploadView,
    ReceiptImageView,
)
from scheduling.views.free_slots import FreeSlotsView
from accounts.views.auth import (
    LoginView, RefreshView, RegisterView, RequestOtpView, SetPasswordView,
    VerifyOtpView,
)
from catalog.views.service import ServiceViewSet

service_list = ServiceViewSet.as_view({"get": "list", "post": "create"})
service_detail = ServiceViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
from catalog.views.provider import ProviderViewSet

provider_list = ProviderViewSet.as_view({"get": "list", "post": "create"})
provider_detail = ProviderViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
from catalog.views.schedule import TimeOffViewSet, WorkingHourViewSet

working_hour_list = WorkingHourViewSet.as_view({"get": "list", "post": "create"})
working_hour_detail = WorkingHourViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
time_off_list = TimeOffViewSet.as_view({"get": "list", "post": "create"})
time_off_detail = TimeOffViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
from catalog.views.extras import CustomFieldDefinitionViewSet, ServiceAddonViewSet

custom_field_list = CustomFieldDefinitionViewSet.as_view({"get": "list", "post": "create"})
custom_field_detail = CustomFieldDefinitionViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
addon_list = ServiceAddonViewSet.as_view({"get": "list", "post": "create"})
addon_detail = ServiceAddonViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
from businesses.views.business import BusinessViewSet
from businesses.views.categories import BusinessCategoryListView
from businesses.views.gallery import BusinessGalleryImageView, BusinessGalleryView
from businesses.views.public import PublicBusinessListView, PublicBusinessPageView

business_list = BusinessViewSet.as_view({"get": "list", "post": "create"})
business_detail = BusinessViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)


urlpatterns = [
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("admin/", admin.site.urls),
    path(
        "api/v1/public/businesses/<slug:slug>/",
        PublicBusinessPageView.as_view(),
        name="public-business-page",
    ),
    path(
        "api/v1/public/businesses/",
        PublicBusinessListView.as_view(),
        name="public-business-list",
    ),
    path(
        "api/v1/business-categories/",
        BusinessCategoryListView.as_view(),
        name="business-categories",
    ),
    path("api/v1/free-slots/", FreeSlotsView.as_view(), name="free-slots"),
    path("api/v1/bookings/", CreateBookingView.as_view(), name="create-booking"),
    path(
        "api/v1/bookings/mine/",
        CustomerBookingListView.as_view(),
        name="customer-booking-list",
    ),
    path(
        "api/v1/bookings/<uuid:public_id>/",
        CustomerBookingDetailView.as_view(),
        name="customer-booking-detail",
    ),
    path("api/v1/auth/register/", RegisterView.as_view(), name="register"),
    path("api/v1/auth/login/", LoginView.as_view(), name="login"),
    path("api/v1/auth/request-otp/", RequestOtpView.as_view(), name="request-otp"),
    path("api/v1/auth/verify-otp/", VerifyOtpView.as_view(), name="verify-otp"),
    path("api/v1/auth/set-password/", SetPasswordView.as_view(), name="set-password"),
    path("api/v1/auth/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("api/v1/bookings/<uuid:public_id>/cancel/",CancelBookingView.as_view(),name="cancel-booking",),
    path("api/v1/bookings/<uuid:public_id>/reschedule/",RescheduleBookingView.as_view(),name="reschedule-booking",),
    path("api/v1/bookings/<uuid:public_id>/timeline/",AppointmentTimelineView.as_view(),name="appointment-timeline",),
    path("api/v1/bookings/<uuid:public_id>/receipt/", CustomerReceiptUploadView.as_view(), name="receipt-upload"),
    path("api/v1/bookings/<uuid:public_id>/receipts/", CustomerReceiptListView.as_view(), name="customer-receipt-list"),
    path("api/v1/receipts/<int:receipt_pk>/image/", ReceiptImageView.as_view(), name="receipt-image"),
    path("api/v1/businesses/<int:business_pk>/receipts/", BusinessReceiptListView.as_view(), name="business-receipt-list"),
    path("api/v1/businesses/<int:business_pk>/receipts/<int:receipt_pk>/<str:action>/", BusinessReceiptReviewView.as_view(), name="business-receipt-review"),
    path("api/v1/businesses/<int:business_pk>/bookings/", BusinessBookingListView.as_view(), name="business-booking-list"),
    path("api/v1/businesses/<int:business_pk>/services/", service_list, name="service-list"),
    path("api/v1/businesses/<int:business_pk>/services/<int:pk>/", service_detail, name="service-detail"),
    path("api/v1/businesses/<int:business_pk>/providers/", provider_list, name="provider-list"),
    path("api/v1/businesses/<int:business_pk>/providers/<int:pk>/", provider_detail, name="provider-detail"),
    path("api/v1/businesses/<int:business_pk>/providers/<int:provider_pk>/working-hours/", working_hour_list, name="working-hour-list"),
    path("api/v1/businesses/<int:business_pk>/providers/<int:provider_pk>/working-hours/<int:pk>/", working_hour_detail, name="working-hour-detail"),
    path("api/v1/businesses/<int:business_pk>/providers/<int:provider_pk>/time-offs/", time_off_list, name="time-off-list"),
    path("api/v1/businesses/<int:business_pk>/providers/<int:provider_pk>/time-offs/<int:pk>/", time_off_detail, name="time-off-detail"),
    path("api/v1/businesses/<int:business_pk>/services/<int:service_pk>/custom-fields/", custom_field_list, name="custom-field-list"),
    path("api/v1/businesses/<int:business_pk>/services/<int:service_pk>/custom-fields/<int:pk>/", custom_field_detail, name="custom-field-detail"),
    path("api/v1/businesses/<int:business_pk>/services/<int:service_pk>/addons/", addon_list, name="addon-list"),
    path("api/v1/businesses/<int:business_pk>/services/<int:service_pk>/addons/<int:pk>/", addon_detail, name="addon-detail"),
    path("api/v1/businesses/", business_list, name="business-list"),
    path(
        "api/v1/businesses/<int:business_pk>/gallery/",
        BusinessGalleryView.as_view(),
        name="business-gallery",
    ),
    path(
        "api/v1/businesses/<int:business_pk>/gallery/<int:pk>/",
        BusinessGalleryImageView.as_view(),
        name="business-gallery-image",
    ),
    path("api/v1/businesses/<int:pk>/", business_detail, name="business-detail"),  
]

if settings.DEBUG:
    urlpatterns += [
        path(
            "media/<path:path>",
            serve,
            {"document_root": settings.MEDIA_ROOT},
            name="media",
        ),
    ]
