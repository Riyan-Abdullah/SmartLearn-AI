"""
Forms for creating and updating AcademicRecord instances safely.
"""

from django import forms
from django.contrib.auth import get_user_model
from .models import AcademicRecord

User = get_user_model()

INPUT_CLASSES = (
    "block w-full rounded-lg border border-border-strong bg-white px-3.5 py-2.5 "
    "text-sm text-ink-primary placeholder:text-ink-muted shadow-2xs transition-colors "
    "focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
)


class AcademicRecordForm(forms.ModelForm):
    """Form used by approved teachers to enter or update student academic records."""

    student = forms.ModelChoiceField(
        queryset=User.objects.filter(
            role="STUDENT",
            is_active=True,
            is_staff=False,
            is_superuser=False,
        ).order_by("first_name", "last_name", "username"),
        label="Student",
        empty_label="Select a student...",
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )

    class Meta:
        model = AcademicRecord
        fields = (
            "student",
            "study_time_category",
            "study_hours_per_week",
            "attendance_percentage",
            "assignment_score",
            "absences",
            "past_failures",
            "first_period_grade",
            "second_period_grade",
            "notes",
        )
        labels = {
            "study_time_category": "Weekly Study Time Category (1–4)",
            "study_hours_per_week": "Study Hours per Week (Optional)",
            "attendance_percentage": "Attendance Percentage (0–100%)",
            "assignment_score": "Assignment Score (0–100%)",
            "absences": "Absences (Count)",
            "past_failures": "Past Class Failures (0–4)",
            "first_period_grade": "First Period Grade — G1 (0–20)",
            "second_period_grade": "Second Period Grade — G2 (0–20)",
            "notes": "Teacher Notes (Optional)",
        }
        widgets = {
            "study_time_category": forms.Select(attrs={"class": INPUT_CLASSES}),
            "study_hours_per_week": forms.NumberInput(
                attrs={"class": INPUT_CLASSES, "step": "0.5", "min": "0", "max": "168", "placeholder": "e.g. 6.5"}
            ),
            "attendance_percentage": forms.NumberInput(
                attrs={"class": INPUT_CLASSES, "step": "0.1", "min": "0", "max": "100", "placeholder": "0–100"}
            ),
            "assignment_score": forms.NumberInput(
                attrs={"class": INPUT_CLASSES, "step": "0.1", "min": "0", "max": "100", "placeholder": "0–100"}
            ),
            "absences": forms.NumberInput(
                attrs={"class": INPUT_CLASSES, "min": "0", "max": "200", "placeholder": "e.g. 2"}
            ),
            "past_failures": forms.NumberInput(
                attrs={"class": INPUT_CLASSES, "min": "0", "max": "4", "placeholder": "0–4"}
            ),
            "first_period_grade": forms.NumberInput(
                attrs={"class": INPUT_CLASSES, "step": "0.5", "min": "0", "max": "20", "placeholder": "0–20 (optional)"}
            ),
            "second_period_grade": forms.NumberInput(
                attrs={"class": INPUT_CLASSES, "step": "0.5", "min": "0", "max": "20", "placeholder": "0–20 (optional)"}
            ),
            "notes": forms.Textarea(
                attrs={"class": INPUT_CLASSES, "rows": 3, "placeholder": "Optional observations or study guidance..."}
            ),
        }
