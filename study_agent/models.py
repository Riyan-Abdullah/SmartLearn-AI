"""
Database models for SmartLearn AI Phase 6 (Agentic AI Study Planner).

Stores persistent agent sessions, auditable tool-call logs, generated study plans,
and individual student-controlled study tasks.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class AgentSession(models.Model):
    """Represents one bounded agentic planning run for an authorized student."""

    class Status(models.TextChoices):
        RUNNING = "RUNNING", _("Running")
        COMPLETED = "COMPLETED", _("Completed")
        FAILED = "FAILED", _("Failed")

    class Language(models.TextChoices):
        ENGLISH = "ENGLISH", _("English")
        ROMAN_URDU = "ROMAN_URDU", _("Roman Urdu")

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="agent_sessions",
        limit_choices_to={"role": "STUDENT"},
        verbose_name=_("student"),
    )
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="initiated_agent_sessions",
        verbose_name=_("initiated by"),
    )
    goal = models.TextField(_("study goal"))
    target_subjects = models.TextField(
        _("target subjects / topics"),
        blank=True,
        help_text=_("Optional comma-separated subjects/topics stated by the user."),
    )
    available_hours_per_day = models.DecimalField(
        _("available hours per day"),
        max_digits=4,
        decimal_places=1,
        default=2.0,
        validators=[MinValueValidator(0.5), MaxValueValidator(12.0)],
    )
    plan_days = models.PositiveSmallIntegerField(
        _("plan duration (days)"),
        default=7,
        validators=[MinValueValidator(1), MaxValueValidator(14)],
    )
    language = models.CharField(
        _("language"),
        max_length=20,
        choices=Language.choices,
        default=Language.ENGLISH,
    )
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.RUNNING,
        db_index=True,
    )
    final_summary = models.TextField(_("agent final summary"), blank=True)
    error_message = models.CharField(
        _("safe error message"),
        max_length=255,
        blank=True,
    )
    model_name = models.CharField(_("AI model"), max_length=80, blank=True)
    total_steps = models.PositiveSmallIntegerField(_("tool-loop steps executed"), default=0)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(_("completed at"), null=True, blank=True)

    class Meta:
        verbose_name = _("agent session")
        verbose_name_plural = _("agent sessions")
        ordering = ["-created_at"]

    def __str__(self):
        return f"AgentSession #{self.pk or 'new'} — {self.student.display_name} ({self.status})"

    def clean(self):
        super().clean()
        if self.student_id and not self.student.is_student:
            raise ValidationError({"student": _("Target user must have the STUDENT role.")})


class AgentToolCall(models.Model):
    """Auditable log of one tool call executed during an AgentSession."""

    class Status(models.TextChoices):
        SUCCESS = "SUCCESS", _("Success")
        ERROR = "ERROR", _("Error")

    session = models.ForeignKey(
        AgentSession,
        on_delete=models.CASCADE,
        related_name="tool_calls",
        verbose_name=_("agent session"),
    )
    step_number = models.PositiveSmallIntegerField(_("step number"))
    tool_name = models.CharField(_("tool name"), max_length=80, db_index=True)
    input_args = models.JSONField(_("sanitized input args"), default=dict, blank=True)
    output_payload = models.JSONField(_("tool output payload"), default=dict, blank=True)
    status = models.CharField(_("status"), max_length=15, choices=Status.choices)
    execution_ms = models.PositiveIntegerField(_("execution time (ms)"), default=0)
    error_message = models.CharField(_("safe error message"), max_length=255, blank=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("agent tool call")
        verbose_name_plural = _("agent tool calls")
        ordering = ["step_number", "pk"]

    def __str__(self):
        return f"Step {self.step_number}: {self.tool_name} ({self.status})"


class StudyPlan(models.Model):
    """Persistent personalized study roadmap generated via the Agentic AI planner."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_plans",
        limit_choices_to={"role": "STUDENT"},
        verbose_name=_("student"),
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_study_plans",
        verbose_name=_("created by"),
    )
    session = models.OneToOneField(
        AgentSession,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="study_plan",
        verbose_name=_("agent session"),
    )
    title = models.CharField(_("plan title"), max_length=200)
    summary = models.TextField(_("plan summary"), blank=True)
    duration_days = models.PositiveSmallIntegerField(
        _("duration (days)"),
        validators=[MinValueValidator(1), MaxValueValidator(14)],
    )
    start_date = models.DateField(_("start date"))
    focus_areas = models.JSONField(_("identified focus areas"), default=list, blank=True)
    recommended_resources = models.JSONField(_("recommended resources"), default=list, blank=True)
    is_active = models.BooleanField(_("active plan"), default=True, db_index=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("study plan")
        verbose_name_plural = _("study plans")
        ordering = ["-is_active", "-created_at"]

    def __str__(self):
        return f"{self.title} — {self.student.display_name}"

    @property
    def total_tasks_count(self) -> int:
        return self.tasks.count()

    @property
    def completed_tasks_count(self) -> int:
        return self.tasks.filter(status=StudyTask.Status.COMPLETED).count()

    @property
    def completion_percentage(self) -> int:
        total = self.total_tasks_count
        if total == 0:
            return 0
        return round((self.completed_tasks_count / total) * 100)


class StudyTask(models.Model):
    """Actionable daily task belonging to a StudyPlan (status updated ONLY by owning student)."""

    class Priority(models.TextChoices):
        HIGH = "HIGH", _("High")
        MEDIUM = "MEDIUM", _("Medium")
        LOW = "LOW", _("Low")

    class Status(models.TextChoices):
        TODO = "TODO", _("To Do")
        IN_PROGRESS = "IN_PROGRESS", _("In Progress")
        COMPLETED = "COMPLETED", _("Completed")
        SKIPPED = "SKIPPED", _("Skipped")

    plan = models.ForeignKey(
        StudyPlan,
        on_delete=models.CASCADE,
        related_name="tasks",
        verbose_name=_("study plan"),
    )
    day_number = models.PositiveSmallIntegerField(
        _("day number"),
        validators=[MinValueValidator(1), MaxValueValidator(14)],
    )
    subject_or_topic = models.CharField(_("subject / topic"), max_length=120)
    title = models.CharField(_("task title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    estimated_minutes = models.PositiveIntegerField(
        _("estimated minutes"),
        validators=[MinValueValidator(10), MaxValueValidator(360)],
    )
    priority = models.CharField(
        _("priority"),
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    status = models.CharField(
        _("status"),
        max_length=15,
        choices=Status.choices,
        default=Status.TODO,
        db_index=True,
    )
    completed_at = models.DateTimeField(_("completed at"), null=True, blank=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("study task")
        verbose_name_plural = _("study tasks")
        ordering = ["day_number", "-priority", "pk"]

    def __str__(self):
        return f"Day {self.day_number}: {self.title} ({self.status})"
