from rest_framework.permissions import BasePermission

from businesses.models import Business, Membership


def _business_of(obj):
    """از روی هر آبجکت (خدمت، ارائه‌دهنده، ساعت کاری...) کسب‌وکارش رو پیدا می‌کنه."""
    if isinstance(obj, Business):
        return obj
    business = getattr(obj, "business", None)
    if business is not None:
        return business
    provider = getattr(obj, "provider", None)
    if provider is not None:
        return getattr(provider, "business", None)
    service = getattr(obj, "service", None)
    if service is not None:
        return getattr(service, "business", None)
    return None


class BusinessPermission(BasePermission):
    """دسترسی به یک کسب‌وکار: فقط عضو فعال اون کسب‌وکار.

    هر ViewSet مقدار required_permission رو تعیین می‌کنه؛
    صاحب کسب‌وکار از همه‌چیز رد می‌شه.
    """

    required_permission = None

    def _has_access(self, user, business):
        if not user or not user.is_authenticated:
            return False
        if business is None:
            return False
        try:
            membership = Membership.objects.get(
                user=user, business=business, is_active=True
            )
        except Membership.DoesNotExist:
            return False
        if membership.is_owner:
            return True
        if self.required_permission is None:
            return True
        return self.required_permission in (membership.permissions or [])

    def has_permission(self, request, view):
        business_pk = view.kwargs.get("business_pk")
        if business_pk is None:
            return False
        try:
            business = Business.objects.get(pk=business_pk)
        except Business.DoesNotExist:
            return False
        return self._has_access(request.user, business)

    def has_object_permission(self, request, view, obj):
        return self._has_access(request.user, _business_of(obj))