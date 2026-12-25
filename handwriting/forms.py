"""Validated image upload form for student handwritten word submissions."""

import os
from django import forms
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

from .models import HandwritingSubmission

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


class HandwritingUploadForm(forms.ModelForm):
    """Validates image extension, size (<=5 MB), and real image contents via Pillow."""

    image = forms.ImageField(
        label="Handwritten Word Image",
        help_text="Upload a single handwritten word image (PNG, JPG, JPEG, or WebP · max 5 MB).",
        widget=forms.ClearableFileInput(
            attrs={
                "accept": ".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp",
                "class": (
                    "block w-full text-sm text-ink-secondary "
                    "file:mr-4 file:rounded-lg file:border-0 file:bg-navy-800 "
                    "file:px-4 file:py-2.5 file:text-xs file:font-semibold file:text-white "
                    "hover:file:bg-navy-900 file:cursor-pointer"
                ),
            }
        ),
    )

    class Meta:
        model = HandwritingSubmission
        fields = ("image",)

    def clean_image(self):
        uploaded = self.cleaned_data.get("image")
        if not uploaded:
            raise ValidationError("Please select an image file to upload.")

        if uploaded.size > MAX_IMAGE_BYTES:
            raise ValidationError("Image file must be 5 MB or smaller.")

        _, ext = os.path.splitext(uploaded.name or "")
        if ext.lower() not in ALLOWED_EXTENSIONS:
            raise ValidationError("Unsupported file type. Please upload PNG, JPG, JPEG, or WebP.")

        try:
            uploaded.seek(0)
            with Image.open(uploaded) as img:
                img.verify()
                img_format = img.format
            uploaded.seek(0)
        except (UnidentifiedImageError, OSError, ValueError):
            raise ValidationError("The uploaded file is not a valid or readable image.")

        if img_format not in ALLOWED_FORMATS:
            raise ValidationError("Unsupported image format. Please upload PNG, JPG, JPEG, or WebP.")

        return uploaded
