"""Portrait uploads: check the size, then re-encode to a small WebP.

Re-encoding drops the metadata a phone adds (such as the GPS position) and guarantees
that the file we later serve really is an image.
"""

from io import BytesIO
from uuid import uuid4

from django import forms
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext as _
from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
MAX_SIDE = 1000


def clean_portrait(upload: object) -> object:
    """Use in clean_photo(). Passes through an empty, cleared or unchanged value."""
    if not isinstance(upload, UploadedFile):
        return upload
    if upload.size > MAX_BYTES:
        raise forms.ValidationError(_("The photo is too large. Choose one under 5 MB."))
    try:
        upload.seek(0)
        with Image.open(upload, formats=("JPEG", "PNG", "WEBP")) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise forms.ValidationError(_("Use a JPG, PNG or WebP photo.")) from exc
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    out = BytesIO()
    image.save(out, "WEBP", quality=85)
    return ContentFile(out.getvalue(), name=f"{uuid4().hex}.webp")


class PortraitForm(forms.ModelForm):
    """Base for any model form with a `photo` field."""

    def clean_photo(self) -> object:
        return clean_portrait(self.cleaned_data.get("photo"))
