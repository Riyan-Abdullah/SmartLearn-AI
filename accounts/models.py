"""
Custom user model for SmartLearn AI.

Supports two application roles:
- STUDENT: Automatically active upon registration.
- TEACHER: Requires administrator approval before accessing the teacher dashboard.
"""

import os
import uuid
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


def profile_image_upload_path(instance, filename):
    """Store profile images under a random UUID filename to prevent collisions and path issues."""
    _, ext = os.path.splitext(filename)
    ext = ext.lower() if ext else ".jpg"
    return f"profile_images/{uuid.uuid4().hex}{ext}"


class CustomUser(AbstractUser):
    """Custom Django user model with role-based access and teacher approval tracking."""

    class Role(models.TextChoices):
        STUDENT = "STUDENT", _("Student")
        TEACHER = "TEACHER", _("Teacher")

    class ApprovalStatus(models.TextChoices):
        NOT_APPLICABLE = "NOT_APPLICABLE", _("Not Applicable")
        PENDING = "PENDING", _("Pending Approval")
        APPROVED = "APPROVED", _("Approved")
        REJECTED = "REJECTED", _("Rejected")

    email = models.EmailField(
        _("email address"),
        unique=True,
        error_messages={
            "unique": _("An account with this email address already exists."),
        },
    )
    role = models.CharField(
        _("role"),
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )
    profile_image = models.ImageField(
        _("profile image"),
        upload_to=profile_image_upload_path,
        blank=True,
        null=True,
    )
    phone_number = models.CharField(
        _("phone number"),
        max_length=20,
        blank=True,
    )
    teacher_approval_status = models.CharField(
        _("teacher approval status"),
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.NOT_APPLICABLE,
        db_index=True,
    )
    created_at = models.DateTimeField(
        _("account created"),
        auto_now_add=True,
    )

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()
        if self.username:
            self.username = self.username.strip()
        if self.role == self.Role.STUDENT:
            self.teacher_approval_status = self.ApprovalStatus.NOT_APPLICABLE
        elif (
            self.role == self.Role.TEACHER
            and self.teacher_approval_status == self.ApprovalStatus.NOT_APPLICABLE
        ):
            self.teacher_approval_status = self.ApprovalStatus.PENDING

        # Guard against case-insensitive duplicate emails
        if self.email:
            qs = CustomUser.objects.filter(email__iexact=self.email)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError(
                    {"email": _("An account with this email address already exists.")}
                )

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.role == self.Role.STUDENT:
            self.teacher_approval_status = self.ApprovalStatus.NOT_APPLICABLE
        elif (
            self.role == self.Role.TEACHER
            and self.teacher_approval_status == self.ApprovalStatus.NOT_APPLICABLE
        ):
            self.teacher_approval_status = self.ApprovalStatus.PENDING
        super().save(*args, **kwargs)

    @property
    def is_student(self):
        return (
            self.role == self.Role.STUDENT
            and not self.is_staff
            and not self.is_superuser
        )

    @property
    def is_teacher(self):
        return self.role == self.Role.TEACHER

    @property
    def is_approved_teacher(self):
        return (
            self.role == self.Role.TEACHER
            and self.teacher_approval_status == self.ApprovalStatus.APPROVED
        )

    @property
    def is_pending_teacher(self):
        return (
            self.role == self.Role.TEACHER
            and self.teacher_approval_status == self.ApprovalStatus.PENDING
        )

    @property
    def is_rejected_teacher(self):
        return (
            self.role == self.Role.TEACHER
            and self.teacher_approval_status == self.ApprovalStatus.REJECTED
        )

    @property
    def display_name(self):
        full_name = self.get_full_name().strip()
        return full_name or self.username

    @property
    def initials(self):
        first = (self.first_name or "").strip()
        last = (self.last_name or "").strip()
        if first and last:
            return f"{first[0]}{last[0]}".upper()
        if first:
            return first[:2].upper()
        return (self.username or "U")[:2].upper()
