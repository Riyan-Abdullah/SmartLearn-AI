"""
Academic records model for real SmartLearn AI student data.

IMPORTANT: This table stores real institutional records separately from the
public UCI Student Performance dataset used to train initial ML models.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class AcademicRecord(models.Model):
    """Stores a student's academic metrics entered by an approved teacher."""

    STUDY_TIME_CHOICES = [
        (1, _("< 2 hours / week")),
        (2, _("2 to 5 hours / week")),
        (3, _("5 to 10 hours / week")),
        (4, _("> 10 hours / week")),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="academic_records",
        limit_choices_to={"role": "STUDENT"},
        verbose_name=_("student"),
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_academic_records",
        limit_choices_to={"role": "TEACHER"},
        verbose_name=_("teacher"),
    )
    study_time_category = models.PositiveSmallIntegerField(
        _("study time category (1–4)"),
        choices=STUDY_TIME_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(4)],
        help_text=_("Matches UCI scale: 1 (<2h), 2 (2–5h), 3 (5–10h), 4 (>10h)."),
    )
    study_hours_per_week = models.DecimalField(
        _("study hours per week"),
        max_digits=5,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(168)],
        help_text=_("Optional SmartLearn metric (not passed to UCI-trained ML model)."),
    )
    attendance_percentage = models.DecimalField(
        _("attendance percentage"),
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text=_("Range: 0 to 100. Stored for analytics and future models."),
    )
    assignment_score = models.DecimalField(
        _("assignment score"),
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text=_("Range: 0 to 100. Stored for analytics and future models."),
    )
    absences = models.PositiveIntegerField(
        _("absences"),
        validators=[MinValueValidator(0), MaxValueValidator(200)],
        help_text=_("Number of missed classes/sessions (0–200)."),
    )
    past_failures = models.PositiveSmallIntegerField(
        _("past class failures"),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(4)],
        help_text=_("Matches UCI failures scale: 0 to 4 (4 means 4 or more)."),
    )
    first_period_grade = models.DecimalField(
        _("first period grade (G1)"),
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        help_text=_("Scale: 0 to 20. Optional until Period 1 is graded."),
    )
    second_period_grade = models.DecimalField(
        _("second period grade (G2)"),
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        help_text=_("Scale: 0 to 20. Optional until Period 2 is graded."),
    )
    notes = models.TextField(
        _("teacher notes"),
        blank=True,
        help_text=_("Optional feedback or academic context."),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("academic record")
        verbose_name_plural = _("academic records")
        ordering = ["-updated_at", "-created_at"]

    def __str__(self):
        return f"{self.student.display_name} — Record #{self.pk or 'new'}"

    def clean(self):
        super().clean()
        errors = {}
        if self.student_id and not self.student.is_student:
            errors["student"] = _("Selected user must have the STUDENT role.")
        if self.teacher_id:
            if not self.teacher.is_teacher:
                errors["teacher"] = _("Assigned educator must have the TEACHER role.")
            elif not self.teacher.is_approved_teacher:
                errors["teacher"] = _("Only approved teachers can manage academic records.")
        if errors:
            raise ValidationError(errors)

    def get_ml_features(self):
        """
        Return ONLY the exact features on which the UCI Math models were trained.

        Custom SmartLearn fields (attendance_percentage, assignment_score,
        study_hours_per_week) are intentionally excluded.
        """
        return {
            "studytime": self.study_time_category,
            "failures": self.past_failures,
            "absences": self.absences,
            "G1": float(self.first_period_grade) if self.first_period_grade is not None else None,
            "G2": float(self.second_period_grade) if self.second_period_grade is not None else None,
        }
