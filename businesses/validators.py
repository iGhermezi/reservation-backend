from pathlib import Path
from io import BytesIO
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import (
    Image,
    ImageOps,
    UnidentifiedImageError,
)
from PIL import Image as PILImage
DecompressionBombError = PILImage.DecompressionBombError
DecompressionBombWarning = PILImage.DecompressionBombWarning
import warnings


MAX_BUSINESS_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_BUSINESS_IMAGE_FORMATS = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
}
MAX_BUSINESS_IMAGE_PIXELS = 25_000_000
MAX_BUSINESS_IMAGE_DIMENSION = 8000


def business_image_upload_to(instance, filename):
    folder = "businesses"
    if isinstance(instance, object) and instance.__class__.__name__ == "BusinessImage":
        folder = "businesses/gallery"
    elif filename:
        folder = "businesses"
    extension = Path(filename).suffix.lower() or ".jpg"
    return f"{folder}/{uuid4().hex}{extension}"


def business_banner_upload_to(instance, filename):
    return f"businesses/banners/{uuid4().hex}{Path(filename).suffix.lower()}"


def business_avatar_upload_to(instance, filename):
    return f"businesses/avatars/{uuid4().hex}{Path(filename).suffix.lower()}"


def business_owner_photo_upload_to(instance, filename):
    return f"businesses/owners/{uuid4().hex}{Path(filename).suffix.lower()}"


def business_gallery_upload_to(instance, filename):
    return f"businesses/gallery/{uuid4().hex}{Path(filename).suffix.lower()}"


def validate_business_image(upload):
    if upload.size > MAX_BUSINESS_IMAGE_SIZE_BYTES:
        raise ValidationError("Business images must be no larger than 5 MB.")

    extension = Path(upload.name).suffix.lower()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", DecompressionBombWarning)
            image = Image.open(upload)
            image_format = image.format
            width, height = image.size
            if (
                width > MAX_BUSINESS_IMAGE_DIMENSION
                or height > MAX_BUSINESS_IMAGE_DIMENSION
                or width * height > MAX_BUSINESS_IMAGE_PIXELS
            ):
                raise ValidationError(
                    "Business image dimensions are too large."
                )
            image.verify()
    except (DecompressionBombError, DecompressionBombWarning, UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError(
            "Upload a valid JPEG, PNG or WebP image."
        ) from exc
    finally:
        upload.seek(0)

    if extension not in ALLOWED_BUSINESS_IMAGE_FORMATS.get(image_format, set()):
        raise ValidationError("Upload a valid JPEG, PNG or WebP image.")


def sanitize_business_image(upload):
    validate_business_image(upload)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", DecompressionBombWarning)
            image = Image.open(upload)
            width, height = image.size
            if (
                width > MAX_BUSINESS_IMAGE_DIMENSION
                or height > MAX_BUSINESS_IMAGE_DIMENSION
                or width * height > MAX_BUSINESS_IMAGE_PIXELS
            ):
                raise ValidationError("Business image dimensions are too large.")
        image_format = image.format
        image = ImageOps.exif_transpose(image)
        image.load()
        image.info.pop("exif", None)
        output = BytesIO()
        save_kwargs = {}
        image.save(output, format=image_format, **save_kwargs)
    except (DecompressionBombError, DecompressionBombWarning, UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError(
            "Upload a valid JPEG, PNG or WebP image."
        ) from exc
    finally:
        upload.seek(0)

    content_type = {
        "JPEG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
    }[image_format]
    return SimpleUploadedFile(
        upload.name,
        output.getvalue(),
        content_type=content_type,
    )
