from pathlib import Path
from io import BytesIO
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, UnidentifiedImageError


MAX_BUSINESS_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_BUSINESS_IMAGE_FORMATS = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
}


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
        image = Image.open(upload)
        image_format = image.format
        image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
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
        image = Image.open(upload)
        image_format = image.format
        image.load()
        if "exif" in image.info:
            image.info.pop("exif", None)
        output = BytesIO()
        save_kwargs = {}
        if image_format == "JPEG":
            save_kwargs["exif"] = b""
        image.save(output, format=image_format, **save_kwargs)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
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
