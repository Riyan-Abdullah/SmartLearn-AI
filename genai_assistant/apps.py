from django.apps import AppConfig


class GenaiAssistantConfig(AppConfig):
    default_default_auto_field = "django.db.models.BigAutoField"
    default_auto_field = "django.db.models.BigAutoField"
    name = "genai_assistant"
    verbose_name = "Generative AI Assistant"
