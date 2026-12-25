"""
Database models for SmartLearn AI Phase 5 (Generative AI).

Stores per-user generated study materials and multi-turn educational chat history.
All records are strictly scoped to their owning `CustomUser` via server-side RBAC.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class GeneratedContent(models.Model):
    """Stores outputs from AI Notes, MCQ Generator, Topic Explainer, and Summarizer."""

    class FeatureType(models.TextChoices):
        NOTES = "NOTES", _("AI Notes")
        MCQ = "MCQ", _("AI MCQs")
        EXPLAINER = "EXPLAINER", _("AI Topic Explainer")
        SUMMARY = "SUMMARY", _("AI Summary")

    class Language(models.TextChoices):
        ENGLISH = "ENGLISH", _("English")
        ROMAN_URDU = "ROMAN_URDU", _("Roman Urdu")

    class Difficulty(models.TextChoices):
        EASY = "EASY", _("Easy")
        MEDIUM = "MEDIUM", _("Medium")
        HARD = "HARD", _("Hard")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="generated_contents",
        verbose_name=_("owner"),
    )
    feature_type = models.CharField(
        _("feature type"),
        max_length=20,
        choices=FeatureType.choices,
        db_index=True,
    )
    title = models.CharField(_("title / topic"), max_length=255)
    language = models.CharField(
        _("language"),
        max_length=20,
        choices=Language.choices,
        default=Language.ENGLISH,
    )
    difficulty = models.CharField(
        _("difficulty"),
        max_length=15,
        choices=Difficulty.choices,
        blank=True,
    )
    question_count = models.PositiveSmallIntegerField(
        _("question count"),
        null=True,
        blank=True,
    )
    input_text = models.TextField(_("user input / source text"))
    output_text = models.TextField(_("generated markdown output"))
    structured_payload = models.JSONField(
        _("structured payload"),
        null=True,
        blank=True,
        help_text=_("Validated structured JSON (e.g., MCQs with options, answer, explanation)."),
    )
    provider_name = models.CharField(_("AI provider"), max_length=40, default="gemini")
    model_name = models.CharField(_("AI model"), max_length=80, blank=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("generated content")
        verbose_name_plural = _("generated contents")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_feature_type_display()} — {self.title[:50]} ({self.user.username})"


class ChatSession(models.Model):
    """Represents a multi-turn educational chat conversation owned by one user."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_chat_sessions",
        verbose_name=_("owner"),
    )
    title = models.CharField(_("conversation title"), max_length=160, default="New Study Chat")
    language = models.CharField(
        _("language"),
        max_length=20,
        choices=GeneratedContent.Language.choices,
        default=GeneratedContent.Language.ENGLISH,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True, db_index=True)

    class Meta:
        verbose_name = _("chat session")
        verbose_name_plural = _("chat sessions")
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.title} ({self.user.username})"


class ChatMessage(models.Model):
    """Individual user or assistant turn within a ChatSession."""

    class Role(models.TextChoices):
        USER = "USER", _("User")
        ASSISTANT = "ASSISTANT", _("Assistant")

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name=_("chat session"),
    )
    role = models.CharField(_("role"), max_length=15, choices=Role.choices)
    content = models.TextField(_("message content"))
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("chat message")
        verbose_name_plural = _("chat messages")
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"{self.role}: {self.content[:40]}"
