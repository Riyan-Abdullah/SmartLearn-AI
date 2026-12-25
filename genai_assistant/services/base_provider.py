"""
Abstract LLM provider interface and typed exceptions.

Typed exceptions allow views to display helpful, safe user-facing messages
without leaking API keys, raw HTTP bodies, or internal tracebacks.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional


class AIProviderError(Exception):
    """Base error for all external LLM provider failures."""

    user_message = "The AI service could not complete your request right now. Please try again."

    def __init__(self, message: Optional[str] = None):
        super().__init__(message or self.user_message)
        self.user_message = message or self.user_message


class AIMissingKeyError(AIProviderError):
    user_message = (
        "The AI service is not configured yet. Please add a valid GEMINI_API_KEY "
        "to your environment configuration."
    )


class AIRateLimitError(AIProviderError):
    user_message = (
        "The AI service rate limit or quota has been reached. "
        "Please wait a moment and try again."
    )


class AITimeoutError(AIProviderError):
    user_message = (
        "The AI service took too long to respond. Please try again with a shorter prompt."
    )


class AIResponseFormatError(AIProviderError):
    user_message = (
        "The AI service returned an unexpected format. Please try generating again."
    )


@dataclass
class AIResponse:
    text: str
    provider_name: str
    model_name: str


class BaseAIProvider(ABC):
    """Abstract interface implemented by concrete LLM providers (e.g., Gemini)."""

    provider_name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if the provider has credentials configured (never exposes secrets)."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.4,
        response_mime_type: Optional[str] = None,
    ) -> AIResponse:
        """Generate a single response for a prompt."""

    @abstractmethod
    def chat(
        self,
        history: List[Dict[str, str]],
        system_instruction: Optional[str] = None,
        temperature: float = 0.5,
    ) -> AIResponse:
        """
        Generate a reply given ordered conversation turns:
        `[{"role": "user" | "assistant", "content": "..."}]`.
        """
