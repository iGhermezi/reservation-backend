from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


MAX_RECEIPT_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_RECEIPT_FORMATS = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
}


def validate_receipt_image(upload):
    if upload.size > MAX_RECEIPT_SIZE_BYTES:
        raise ValidationError("Receipt image must be no larger than 5 MB.")

    extension = Path(upload.name).suffix.lower()
    try:
        image = Image.open(upload)
        image_format = image.format
        image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError("Upload a valid JPEG or PNG image.") from exc
    finally:
        upload.seek(0)

    if extension not in ALLOWED_RECEIPT_FORMATS.get(image_format, set()):
        raise ValidationError("Upload a valid JPEG or PNG image.")
