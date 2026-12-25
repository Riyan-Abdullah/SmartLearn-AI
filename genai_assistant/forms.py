"""Validated forms for all 5 SmartLearn AI Generative AI features."""

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError

from .models import GeneratedContent

INPUT_CLASSES = (
    "block w-full rounded-lg border border-border-strong bg-white px-3.5 py-2.5 "
    "text-sm text-ink-primary placeholder:text-ink-muted shadow-2xs transition-colors "
    "focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
)

LEVEL_CHOICES = [
    ("Beginner / High School", "Beginner / High School"),
    ("Undergraduate", "Undergraduate"),
    ("Exam Revision", "Exam Revision"),
]

SUMMARY_STYLE_CHOICES = [
    ("BULLETS", "Structured Bullet Points"),
    ("CONCISE", "Concise Paragraph"),
    ("KEY_TAKEAWAYS", "Key Takeaways (Exam Prep)"),
]


class NotesGeneratorForm(forms.Form):
    topic = forms.CharField(
        label="Topic",
        min_length=3,
        max_length=200,
        widget=forms.TextInput(
            attrs={"class": INPUT_CLASSES, "placeholder": "e.g., Gradient Descent, Photosynthesis, SQL Joins"}
        ),
    )
    level = forms.ChoiceField(
        label="Academic Level",
        choices=LEVEL_CHOICES,
        initial="Undergraduate",
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    language = forms.ChoiceField(
        label="Output Language",
        choices=GeneratedContent.Language.choices,
        initial=GeneratedContent.Language.ENGLISH,
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    extra_focus = forms.CharField(
        label="Specific Focus (Optional)",
        required=False,
        max_length=400,
        widget=forms.Textarea(
            attrs={
                "class": INPUT_CLASSES,
                "rows": 2,
                "placeholder": "Optional subtopics or concepts to emphasize...",
            }
        ),
    )

    def clean_topic(self):
        val = self.cleaned_data["topic"].strip()
        if len(val) < 3:
            raise ValidationError("Please enter a topic of at least 3 characters.")
        return val


class MCQGeneratorForm(forms.Form):
    topic = forms.CharField(
        label="Topic",
        min_length=3,
        max_length=200,
        widget=forms.TextInput(
            attrs={"class": INPUT_CLASSES, "placeholder": "e.g., Python Data Structures, Neural Networks"}
        ),
    )
    question_count = forms.IntegerField(
        label="Number of Questions",
        min_value=1,
        max_value=15,
        initial=5,
        widget=forms.NumberInput(attrs={"class": INPUT_CLASSES, "min": 1, "max": 15}),
    )
    difficulty = forms.ChoiceField(
        label="Difficulty",
        choices=GeneratedContent.Difficulty.choices,
        initial=GeneratedContent.Difficulty.MEDIUM,
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    language = forms.ChoiceField(
        label="Output Language",
        choices=GeneratedContent.Language.choices,
        initial=GeneratedContent.Language.ENGLISH,
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )

    def clean_topic(self):
        val = self.cleaned_data["topic"].strip()
        if len(val) < 3:
            raise ValidationError("Please enter a topic of at least 3 characters.")
        return val


class TopicExplainerForm(forms.Form):
    topic = forms.CharField(
        label="Topic to Explain",
        min_length=3,
        max_length=200,
        widget=forms.TextInput(
            attrs={"class": INPUT_CLASSES, "placeholder": "e.g., Backpropagation, Recursion, Big-O Notation"}
        ),
    )
    level = forms.ChoiceField(
        label="Explanation Level",
        choices=LEVEL_CHOICES,
        initial="Beginner / High School",
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    language = forms.ChoiceField(
        label="Language",
        choices=GeneratedContent.Language.choices,
        initial=GeneratedContent.Language.ENGLISH,
        help_text="Supports both English and Roman Urdu explanations.",
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    specific_question = forms.CharField(
        label="What confuses you? (Optional)",
        required=False,
        max_length=500,
        widget=forms.Textarea(
            attrs={
                "class": INPUT_CLASSES,
                "rows": 2,
                "placeholder": "Optional question about the topic...",
            }
        ),
    )

    def clean_topic(self):
        val = self.cleaned_data["topic"].strip()
        if len(val) < 3:
            raise ValidationError("Please enter a topic of at least 3 characters.")
        return val


class SummarizerForm(forms.Form):
    title = forms.CharField(
        label="Title (Optional)",
        required=False,
        max_length=120,
        widget=forms.TextInput(
            attrs={"class": INPUT_CLASSES, "placeholder": "e.g., Lecture 4 — Database Normalization"}
        ),
    )
    style = forms.ChoiceField(
        label="Summary Style",
        choices=SUMMARY_STYLE_CHOICES,
        initial="BULLETS",
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    language = forms.ChoiceField(
        label="Output Language",
        choices=GeneratedContent.Language.choices,
        initial=GeneratedContent.Language.ENGLISH,
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )
    source_text = forms.CharField(
        label="Study Material",
        widget=forms.Textarea(
            attrs={
                "class": INPUT_CLASSES,
                "rows": 8,
                "placeholder": "Paste at least 100 characters of lecture notes, article text, or textbook content...",
            }
        ),
    )

    def clean_source_text(self):
        text = self.cleaned_data["source_text"].strip()
        min_len = int(getattr(settings, "AI_MIN_SUMMARY_INPUT", 100))
        max_len = int(getattr(settings, "AI_MAX_SUMMARY_INPUT", 12000))
        if len(text) < min_len:
            raise ValidationError(
                f"Please provide at least {min_len} characters of study material to summarize (currently {len(text)})."
            )
        if len(text) > max_len:
            raise ValidationError(
                f"Study material exceeds the {max_len:,}-character limit (currently {len(text):,}). Please shorten the text."
            )
        return text


class ChatSessionForm(forms.Form):
    language = forms.ChoiceField(
        label="Chat Language",
        choices=GeneratedContent.Language.choices,
        initial=GeneratedContent.Language.ENGLISH,
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )


class ChatMessageForm(forms.Form):
    message = forms.CharField(
        label="Your Question",
        max_length=2000,
        widget=forms.Textarea(
            attrs={
                "class": INPUT_CLASSES,
                "rows": 2,
                "placeholder": "Ask any educational question...",
            }
        ),
    )

    def clean_message(self):
        text = self.cleaned_data["message"].strip()
        max_len = int(getattr(settings, "AI_MAX_CHAT_MESSAGE", 2000))
        if not text:
            raise ValidationError("Please enter a question.")
        if len(text) > max_len:
            raise ValidationError(f"Message cannot exceed {max_len:,} characters.")
        return text
