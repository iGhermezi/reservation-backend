from django.core.exceptions import ValidationError


MAX_BUSINESS_IMAGE_SIZE_BYTES = 5 * 1024 * 1024


def validate_business_image(upload):
    if upload.size > MAX_BUSINESS_IMAGE_SIZE_BYTES:
        raise ValidationError("Business images must be no larger than 5 MB.")
