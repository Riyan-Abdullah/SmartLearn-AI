"""
Google Gemini provider using the official `google-genai` SDK.

Security rules:
- Reads `GEMINI_API_KEY` strictly from Django settings / environment variables.
- Never prints, logs, or includes the API key in error messages.
- Maps SDK errors (auth, quota/429, timeout, network) to safe typed exceptions.
"""

import logging
from typing import Dict, List, Optional

from django.conf import settings

from .base_provider import (
    AIMissingKeyError,
    AIProviderError,
    AIRateLimitError,
    AIResponse,
    AITimeoutError,
    BaseAIProvider,
)

logger = logging.getLogger(__name__)


class GeminiProvider(BaseAIProvider):
    provider_name = "gemini"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ):
        self._api_key = (
            api_key if api_key is not None else getattr(settings, "GEMINI_API_KEY", "")
        ).strip()
        self.model_name = (
            model_name or getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
        ).strip()
        self.timeout_seconds = int(
            timeout_seconds or getattr(settings, "AI_REQUEST_TIMEOUT_SECONDS", 30)
        )

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _get_client(self):
        if not self._api_key:
            raise AIMissingKeyError()
        from google import genai
        from google.genai import types

        # google-genai HttpOptions timeout is specified in milliseconds
        return genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=self.timeout_seconds * 1000),
        )

    def _map_exception(self, exc: Exception) -> AIProviderError:
        """Convert external SDK exceptions into safe, informative errors without leaking secrets."""
        err_name = type(exc).__name__.lower()
        err_text = str(exc).lower()

        if "timeout" in err_name or "timed out" in err_text or "deadline" in err_text:
            logger.warning("Gemini request timed out.")
            return AITimeoutError()

        if (
            "429" in err_text
            or "resource_exhausted" in err_text
            or "quota" in err_text
            or "rate limit" in err_text
        ):
            logger.warning("Gemini rate limit or quota reached.")
            return AIRateLimitError()

        if (
            "api_key" in err_text
            or "api key" in err_text
            or "401" in err_text
            or "403" in err_text
            or "unauthenticated" in err_text
            or "permission_denied" in err_text
        ):
            logger.warning("Gemini authentication/authorization error occurred.")
            return AIProviderError(
                "The configured Gemini API key was rejected or lacks access to the selected model. "
                "Please verify GEMINI_API_KEY and GEMINI_MODEL in your .env file."
            )

        if "404" in err_text or "not_found" in err_text or "not found" in err_text:
            logger.warning("Gemini model not found: %s", self.model_name)
            return AIProviderError(
                "The configured Gemini model could not be found. Please check GEMINI_MODEL in your .env file."
            )

        logger.error("Gemini API error (%s).", type(exc).__name__)
        return AIProviderError()

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.4,
        response_mime_type: Optional[str] = None,
    ) -> AIResponse:
        client = self._get_client()
        from google.genai import types

        config_kwargs = {"temperature": temperature}
        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction
        if response_mime_type:
            config_kwargs["response_mime_type"] = response_mime_type

        try:
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(**config_kwargs),
            )
        except AIProviderError:
            raise
        except Exception as exc:
            raise self._map_exception(exc) from None

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise AIProviderError(
                "The AI service returned an empty response. Please try rephrasing your prompt."
            )
        return AIResponse(
            text=text,
            provider_name=self.provider_name,
            model_name=self.model_name,
        )

    def chat(
        self,
        history: List[Dict[str, str]],
        system_instruction: Optional[str] = None,
        temperature: float = 0.5,
    ) -> AIResponse:
        client = self._get_client()
        from google.genai import types

        contents = []
        for turn in history:
            role = "model" if turn["role"] == "assistant" else "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=turn["content"])],
                )
            )

        config_kwargs = {"temperature": temperature}
        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction

        try:
            response = client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=types.GenerateContentConfig(**config_kwargs),
            )
        except AIProviderError:
            raise
        except Exception as exc:
            raise self._map_exception(exc) from None

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise AIProviderError(
                "The AI assistant returned an empty reply. Please try again."
            )
        return AIResponse(
            text=text,
            provider_name=self.provider_name,
            model_name=self.model_name,
        )

    def generate_step_with_tools(
        self,
        contents: list,
        tool_declarations: list,
        system_instruction: Optional[str] = None,
        temperature: float = 0.25,
    ) -> dict:
        """
        Execute one bounded step of manual Gemini function calling.

        Returns a dict containing:
        - `text`: assistant text (may be empty if emitting function calls)
        - `function_calls`: list of `{"name": str, "args": dict}`
        - `raw_content`: exact `types.Content` returned by Gemini (to preserve thought signatures)
        - `model_name`: resolved Gemini model name
        - `provider_name`: "gemini"
        """
        client = self._get_client()
        from google.genai import types

        tools = [types.Tool(function_declarations=tool_declarations)]
        config_kwargs = {
            "temperature": temperature,
            "tools": tools,
            "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True),
        }
        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction

        try:
            response = client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=types.GenerateContentConfig(**config_kwargs),
            )
        except AIProviderError:
            raise
        except Exception as exc:
            raise self._map_exception(exc) from None

        function_calls = []
        raw_content = None
        candidates = getattr(response, "candidates", None) or []
        if candidates and getattr(candidates[0], "content", None) is not None:
            raw_content = candidates[0].content
            for part in getattr(raw_content, "parts", None) or []:
                fc = getattr(part, "function_call", None)
                if fc is not None and getattr(fc, "name", None):
                    raw_args = getattr(fc, "args", None) or {}
                    function_calls.append({
                        "name": str(fc.name),
                        "args": dict(raw_args) if hasattr(raw_args, "items") else {},
                    })

        text_parts = []
        if raw_content is not None:
            for part in getattr(raw_content, "parts", None) or []:
                txt = getattr(part, "text", None)
                if txt and not getattr(part, "thought", False):
                    text_parts.append(str(txt))
        text = "".join(text_parts).strip()

        return {
            "text": text,
            "function_calls": function_calls,
            "raw_content": raw_content,
            "model_name": self.model_name,
            "provider_name": self.provider_name,
        }
