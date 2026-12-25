"""Configurable AI provider factory."""

from django.conf import settings
from .base_provider import AIProviderError, BaseAIProvider
from .gemini_provider import GeminiProvider


def get_ai_provider() -> BaseAIProvider:
    """Return the configured LLM provider instance (default: Gemini)."""
    provider_name = getattr(settings, "AI_PROVIDER", "gemini").strip().lower()
    if provider_name == "gemini":
        return GeminiProvider()
    raise AIProviderError(
        "The configured AI provider is not supported. Please set AI_PROVIDER=gemini."
    )


def get_provider_status() -> dict:
    """Return safe configuration status for UI banners (never exposes secrets)."""
    try:
        provider = get_ai_provider()
        configured = provider.is_configured()
        model_name = getattr(provider, "model_name", "")
        return {
            "available": configured,
            "provider_name": provider.provider_name,
            "model_name": model_name,
            "message": (
                f"Connected to {provider.provider_name.title()} ({model_name})."
                if configured
                else "AI provider API key is missing. Add GEMINI_API_KEY to your .env file."
            ),
        }
    except AIProviderError as exc:
        return {
            "available": False,
            "provider_name": "",
            "model_name": "",
            "message": exc.user_message,
        }
