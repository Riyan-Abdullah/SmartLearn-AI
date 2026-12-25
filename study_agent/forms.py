"""Validated forms for creating Agentic AI Study Planner sessions."""

from django import forms
from django.core.exceptions import ValidationError

from .models import AgentSession

INPUT_CLASSES = (
    "block w-full rounded-lg border border-border-strong bg-white px-3.5 py-2.5 "
    "text-sm text-ink-primary placeholder:text-ink-muted shadow-2xs transition-colors "
    "focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
)


class StudyPlannerGoalForm(forms.Form):
    """Form used by Students or Approved Teachers to launch a planning agent run."""

    student = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Assigned Student",
        empty_label="Select an assigned student...",
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    goal = forms.CharField(
        label="Study Goal",
        min_length=5,
        max_length=600,
        widget=forms.Textarea(
            attrs={
                "class": INPUT_CLASSES,
                "rows": 3,
                "placeholder": "e.g., Prepare for midterm exams focusing on weak fundamentals and consistent practice.",
            }
        ),
    )
    target_subjects = forms.CharField(
        label="Subjects / Topics to Focus On (Optional)",
        required=False,
        max_length=300,
        help_text="Comma-separated list (e.g., Calculus, Linear Algebra, Python).",
        widget=forms.TextInput(
            attrs={"class": INPUT_CLASSES, "placeholder": "e.g., Math, Data Structures, Algorithms"}
        ),
    )
    plan_days = forms.IntegerField(
        label="Plan Duration (Days)",
        min_value=1,
        max_value=14,
        initial=7,
        widget=forms.NumberInput(attrs={"class": INPUT_CLASSES, "min": 1, "max": 14}),
    )
    available_hours_per_day = forms.DecimalField(
        label="Available Hours / Day",
        min_value=0.5,
        max_value=12.0,
        initial=2.0,
        max_digits=4,
        decimal_places=1,
        widget=forms.NumberInput(
            attrs={"class": INPUT_CLASSES, "step": "0.5", "min": "0.5", "max": "12"}
        ),
    )
    language = forms.ChoiceField(
        label="Output Language",
        choices=AgentSession.Language.choices,
        initial=AgentSession.Language.ENGLISH,
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )

    def __init__(self, *args, user=None, authorized_students_qs=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.is_teacher_mode = bool(user and getattr(user, "is_approved_teacher", False))
        if self.is_teacher_mode and authorized_students_qs is not None:
            self.fields["student"].queryset = authorized_students_qs
            self.fields["student"].required = True
        else:
            self.fields.pop("student", None)

    def clean_goal(self):
        val = self.cleaned_data["goal"].strip()
        if len(val) < 5:
            raise ValidationError("Please describe your study goal (at least 5 characters).")
        return val
