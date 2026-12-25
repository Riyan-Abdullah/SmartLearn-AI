"""
HandwritingSubmission model storing student handwritten word image uploads
and their CRNN recognition status/output.
"""

import os
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


def handwriting_upload_path(instance, filename):
    """Store uploaded handwriting images under a safe UUID filename."""
    _, ext = os.path.splitext(filename or "")
    ext = ext.lower() if ext else ".png"
    return f"handwriting_uploads/{uuid.uuid4().hex}{ext}"


class HandwritingSubmission(models.Model):
    """Represents a single handwritten word image submitted by a student."""

    class Status(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        PROCESSING = "PROCESSING", _("Processing")
        COMPLETED = "COMPLETED", _("Completed")
        FAILED = "FAILED", _("Failed")

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="handwriting_submissions",
        limit_choices_to={"role": "STUDENT"},
        verbose_name=_("student"),
    )
    image = models.ImageField(
        _("handwritten word image"),
        upload_to=handwriting_upload_path,
    )
    recognized_text = models.CharField(
        _("recognized text"),
        max_length=255,
        blank=True,
    )
    processing_status = models.CharField(
        _("processing status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    error_message = models.CharField(
        _("status / error message"),
        max_length=255,
        blank=True,
        help_text=_("Safe, user-friendly message only — never internal paths or tracebacks."),
    )
    model_version = models.CharField(
        _("model version"),
        max_length=100,
        blank=True,
    )
    created_at = models.DateTimeField(_("submitted at"), auto_now_add=True)
    processed_at = models.DateTimeField(_("processed at"), null=True, blank=True)

    class Meta:
        verbose_name = _("handwriting submission")
        verbose_name_plural = _("handwriting submissions")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student.display_name} — Submission #{self.pk or 'new'} ({self.processing_status})"

    def clean(self):
        super().clean()
        if self.student_id and not self.student.is_student:
            raise ValidationError({"student": _("Submissions must belong to a student account.")})
