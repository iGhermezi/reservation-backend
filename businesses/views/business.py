from django.utils import timezone
from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from businesses.models import PERMISSIONS, Business, Membership
from businesses.permissions import BusinessPermission
from businesses.serializers import BusinessSerializer


class BusinessOwnerPermission(BusinessPermission):
    """فقط صاحب کسب‌وکار — ویرایش اطلاعات کسب‌وکار کار کارمند نیست."""

    def _has_access(self, user, business):
        if not user or not user.is_authenticated or business is None:
            return False
        try:
            membership = Membership.objects.get(
                user=user, business=business, is_active=True
            )
        except Membership.DoesNotExist:
            return False
        return membership.is_owner

    def has_permission(self, request, view):
        business_pk = view.kwargs.get("business_pk", view.kwargs.get("pk"))
        if business_pk is None:
            # لیست کسب‌وکارها: هر کاربر لاگین‌کرده رد می‌شه،
            # چون get_queryset فقط کسب‌وکارهای خودش رو نشون می‌ده.
            return bool(request.user and request.user.is_authenticated)
        try:
            business = Business.objects.get(pk=business_pk)
        except Business.DoesNotExist:
            return False
        return self._has_access(request.user, business)


class BusinessViewSet(ModelViewSet):
    serializer_class = BusinessSerializer
    permission_classes = [IsAuthenticated, BusinessOwnerPermission]

    def get_serializer_class(self):
        return BusinessSerializer

    def get_queryset(self):
        return Business.objects.filter(
            memberships__user=self.request.user,
            memberships__is_active=True,
        ).distinct()

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                business = serializer.save()
                Membership.objects.create(
                    user=self.request.user,
                    business=business,
                    role=Membership.Role.OWNER,
                    permissions=list(PERMISSIONS),
                    created_by=self.request.user,
                )
        except IntegrityError as exc:
            raise ValidationError({"slug": "این نامک قبلا استفاده شده است"}) from exc

    def perform_update(self, serializer):
        old_files = {
            field: getattr(serializer.instance, field).name
            if getattr(serializer.instance, field)
            else None
            for field in ("banner", "avatar", "owner_photo")
        }
        was_active = serializer.instance.is_active
        if was_active and serializer.validated_data.get("is_active") is False:
            serializer.save(
                deactivated_by=Business.DeactivatedBy.OWNER,
                deactivated_at=timezone.now(),
            )
        elif serializer.validated_data.get("is_active") is True:
            if (
                not was_active
                and serializer.instance.deactivated_by
                == Business.DeactivatedBy.SUPPORT
            ):
                raise PermissionDenied(
                    "فعال‌سازی کسب‌وکار تعلیق‌شده توسط پشتیبانی مجاز نیست"
                )
            serializer.save(
                deactivated_by=None,
                deactivated_at=None,
                deactivated_reason="",
            )
        else:
            serializer.save()
        for field, old_name in old_files.items():
            new_file = getattr(serializer.instance, field)
            new_name = new_file.name if new_file else None
            if old_name and old_name != new_name:
                storage = new_file.storage if new_file else serializer.instance._meta.get_field(field).storage
                transaction.on_commit(lambda name=old_name, store=storage: store.delete(name))

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.deactivated_by = Business.DeactivatedBy.OWNER
        instance.deactivated_at = timezone.now()
        instance.save(
            update_fields=[
                "is_active",
                "deactivated_by",
                "deactivated_at",
                "updated_at",
            ]
        )