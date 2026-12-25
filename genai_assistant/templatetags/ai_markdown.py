"""Custom Django template filter rendering AI Markdown safely via nh3."""

from django import template
from django.utils.safestring import mark_safe
from genai_assistant.services.rendering import render_safe_markdown

register = template.Library()


@register.filter(name="safe_ai_markdown")
def safe_ai_markdown(value):
    return mark_safe(render_safe_markdown(value))
