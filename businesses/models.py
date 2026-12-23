from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q, UniqueConstraint

from core.models import BaseModel
from businesses.validators import (
    business_avatar_upload_to,
    business_banner_upload_to,
    business_gallery_upload_to,
    business_owner_photo_upload_to,
    validate_business_image,
)


class Business(BaseModel):
    class Category(models.TextChoices):
        CAR = "car", "خودرو"
        CLINIC = "clinic", "کلینیک"
        GARAGE = "garage", "تعمیرگاه"
        HOUSE = "house", "خانه"
        BEAUTY = "beauty", "زیبایی"
        STORAGE = "storage", "انبار"
        OTHER = "other", "سایر"

    class ServiceMode(models.TextChoices):
        ONSITE = "onsite", "حضوری"
        REMOTE = "remote", "غیرحضوری"
        BOTH = "both", "حضوری و غیرحضوری"

    class DeactivatedBy(models.TextChoices):
        OWNER = "owner", "Owner"
        SUPPORT = "support", "Support"

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        blank=True,
        default="",
    )
    category_other = models.CharField(max_length=100, blank=True, default="")
    theme_color = models.CharField(max_length=7, default="#e8b04b")
    short_description = models.CharField(max_length=120, blank=True, default="")
    province = models.CharField(max_length=100, blank=True, default="")
    address = models.TextField(blank=True, default="")
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        null=True,
        blank=True,
    )
    service_mode = models.CharField(
        max_length=10,
        choices=ServiceMode.choices,
        default=ServiceMode.ONSITE,
    )
    contacts = models.JSONField(default=dict, blank=True)
    owner_profile = models.JSONField(default=dict, blank=True)
    banner = models.ImageField(
        upload_to=business_banner_upload_to,
        null=True,
        blank=True,
    )
    avatar = models.ImageField(
        upload_to=business_avatar_upload_to,
        null=True,
        blank=True,
    )
    owner_photo = models.ImageField(
        upload_to=business_owner_photo_upload_to,
        null=True,
        blank=True,
    )
    owner_photo_visible = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    deactivated_by = models.CharField(
        max_length=20,
        choices=DeactivatedBy.choices,
        null=True,
        blank=True,
    )
    deactivated_reason = models.TextField(blank=True, default="")
    deactivated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["city", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.slug})"

    def save(self, *args, **kwargs):
        if self.pk and not self._state.adding:
            original_slug = type(self).objects.only("slug").get(pk=self.pk).slug
            if self.slug != original_slug:
                raise ValueError("slug قابل تغییر نیست")
        return super().save(*args, **kwargs)


class BusinessImage(BaseModel):
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="gallery_images",
    )
    image = models.ImageField(
        upload_to=business_gallery_upload_to,
        validators=[validate_business_image],
    )
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.business.slug} gallery image {self.pk}"


PERMISSIONS = (
    "appointments.view",
    "appointments.manage",
    "appointments.record_attendance",
    "appointments.view_log",
    "receipts.review",
    "customers.view",
    "services.manage",
    "providers.manage",
    "schedule.manage",
    "extras.manage",
    "page.edit",
)

# قالب‌های آماده دسترسی کارورز
STAFF_PERMISSION_TEMPLATES = {
    "viewer": ["appointments.view"],
    "page_manager": ["appointments.view", "page.edit"],
    "full": list(PERMISSIONS),
}


class Membership(BaseModel):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        STAFF = "staff", "Staff"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STAFF,
    )
    permissions = ArrayField(
        models.CharField(max_length=50),
        default=list,
        blank=True,
    )
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_memberships",
    )

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=["user", "business"],
                name="unique_membership",
            ),
            UniqueConstraint(
                fields=["business"],
                condition=Q(role="owner", is_active=True),
                name="unique_active_owner_per_business",
            ),
        ]
        indexes = [
            models.Index(fields=["business", "is_active"]),
            models.Index(fields=["user", "is_active"]),
        ]

    def __str__(self):
        return f"{self.user} - {self.business.slug} ({self.role})"

    @property
    def is_owner(self):
        return self.role == self.Role.OWNER and self.is_active

    def has_permission(self, code):
        if not self.is_active:
            return False
        if self.role == self.Role.OWNER:
            return True
        return code in self.permissions