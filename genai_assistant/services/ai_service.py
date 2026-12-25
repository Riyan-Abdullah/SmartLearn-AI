"""
High-level orchestration service connecting forms, prompts, the configured
LLM provider, strict output validation, and database persistence.
"""

import json
import re
from typing import Dict, List

from django.conf import settings
from django.utils import timezone

from genai_assistant.models import ChatMessage, ChatSession, GeneratedContent
from .base_provider import AIResponseFormatError
from .factory import get_ai_provider
from .prompts import (
    build_chat_system_prompt,
    build_explainer_prompt,
    build_mcq_prompt,
    build_notes_prompt,
    build_summarizer_prompt,
)

VALID_OPTION_KEYS = ("A", "B", "C", "D")


def _extract_json_object(raw_text: str) -> dict:
    """Safely parse JSON from LLM output, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIResponseFormatError(
            "Could not parse valid MCQ JSON from the AI response. Please try again."
        ) from exc
    if not isinstance(data, dict):
        raise AIResponseFormatError()
    return data


def _validate_mcq_payload(data: dict, expected_count: int) -> List[Dict]:
    """Ensure every generated MCQ has 4 options (A-D), a valid answer, and an explanation."""
    questions = data.get("questions")
    if not isinstance(questions, list) or not questions:
        raise AIResponseFormatError("The AI did not return any valid questions. Please try again.")

    validated = []
    for item in questions[:expected_count]:
        if not isinstance(item, dict):
            raise AIResponseFormatError()
        q_text = str(item.get("question", "")).strip()
        options = item.get("options")
        correct = str(item.get("correct_option", "")).strip().upper()
        explanation = str(item.get("explanation", "")).strip()

        if not q_text or not isinstance(options, dict):
            raise AIResponseFormatError()
        clean_options = {k: str(options.get(k, "")).strip() for k in VALID_OPTION_KEYS}
        if any(not v for v in clean_options.values()):
            raise AIResponseFormatError("One or more generated questions were missing options.")
        if correct not in VALID_OPTION_KEYS:
            raise AIResponseFormatError("A generated question had an invalid correct option.")
        if not explanation:
            raise AIResponseFormatError("A generated question was missing its explanation.")

        validated.append(
            {
                "question": q_text,
                "options": clean_options,
                "correct_option": correct,
                "explanation": explanation,
            }
        )

    return validated


def _mcqs_to_markdown(topic: str, mcqs: List[Dict]) -> str:
    """Create a plain Markdown representation for archival/export readability."""
    lines = [f"# MCQs: {topic}", ""]
    for idx, q in enumerate(mcqs, start=1):
        lines.append(f"**Q{idx}. {q['question']}**")
        for key in VALID_OPTION_KEYS:
            lines.append(f"- **{key}.** {q['options'][key]}")
        lines.append(f"\n*Answer: {q['correct_option']}* — {q['explanation']}\n")
    return "\n".join(lines)


def generate_notes(user, topic: str, level: str, language: str, extra_focus: str = "") -> GeneratedContent:
    provider = get_ai_provider()
    system, prompt = build_notes_prompt(topic, level, language, extra_focus)
    res = provider.generate(prompt=prompt, system_instruction=system, temperature=0.35)
    return GeneratedContent.objects.create(
        user=user,
        feature_type=GeneratedContent.FeatureType.NOTES,
        title=topic,
        language=language,
        input_text=f"Level: {level}" + (f" | Focus: {extra_focus}" if extra_focus else ""),
        output_text=res.text,
        provider_name=res.provider_name,
        model_name=res.model_name,
    )


def generate_mcqs(user, topic: str, count: int, difficulty: str, language: str) -> GeneratedContent:
    provider = get_ai_provider()
    system, prompt = build_mcq_prompt(topic, count, difficulty, language)
    res = provider.generate(
        prompt=prompt,
        system_instruction=system,
        temperature=0.3,
        response_mime_type="application/json",
    )
    payload = _extract_json_object(res.text)
    validated_mcqs = _validate_mcq_payload(payload, expected_count=count)
    return GeneratedContent.objects.create(
        user=user,
        feature_type=GeneratedContent.FeatureType.MCQ,
        title=topic,
        language=language,
        difficulty=difficulty,
        question_count=len(validated_mcqs),
        input_text=f"Topic: {topic} | Count: {count} | Difficulty: {difficulty}",
        output_text=_mcqs_to_markdown(topic, validated_mcqs),
        structured_payload={"questions": validated_mcqs},
        provider_name=res.provider_name,
        model_name=res.model_name,
    )


def explain_topic(user, topic: str, level: str, language: str, question: str = "") -> GeneratedContent:
    provider = get_ai_provider()
    system, prompt = build_explainer_prompt(topic, level, language, question)
    res = provider.generate(prompt=prompt, system_instruction=system, temperature=0.45)
    return GeneratedContent.objects.create(
        user=user,
        feature_type=GeneratedContent.FeatureType.EXPLAINER,
        title=topic,
        language=language,
        input_text=f"Level: {level}" + (f" | Question: {question}" if question else ""),
        output_text=res.text,
        provider_name=res.provider_name,
        model_name=res.model_name,
    )


def summarize_material(user, title: str, source_text: str, style: str, language: str) -> GeneratedContent:
    provider = get_ai_provider()
    system, prompt = build_summarizer_prompt(source_text, style, language)
    res = provider.generate(prompt=prompt, system_instruction=system, temperature=0.25)
    return GeneratedContent.objects.create(
        user=user,
        feature_type=GeneratedContent.FeatureType.SUMMARY,
        title=title or "Study Material Summary",
        language=language,
        input_text=source_text,
        output_text=res.text,
        provider_name=res.provider_name,
        model_name=res.model_name,
    )


def send_chat_message(session: ChatSession, user_message: str) -> ChatMessage:
    """
    Append user turn, send bounded recent history to the AI provider,
    and persist the assistant reply on success.
    """
    max_turns = int(getattr(settings, "AI_CHAT_HISTORY_TURNS", 10))
    provider = get_ai_provider()

    # Load existing recent context BEFORE creating the new message, then append it
    prior = list(session.messages.order_by("-created_at", "-pk")[:max_turns])
    prior.reverse()
    history = [
        {"role": "assistant" if m.role == ChatMessage.Role.ASSISTANT else "user", "content": m.content}
        for m in prior
    ]
    history.append({"role": "user", "content": user_message})

    system = build_chat_system_prompt(user_role=session.user.role, language=session.language)
    res = provider.chat(history=history, system_instruction=system, temperature=0.5)

    # Persist both turns only after the provider returns a valid response
    ChatMessage.objects.create(session=session, role=ChatMessage.Role.USER, content=user_message)
    assistant_msg = ChatMessage.objects.create(
        session=session, role=ChatMessage.Role.ASSISTANT, content=res.text
    )

    if session.title == "New Study Chat":
        session.title = user_message[:70].strip() or "Study Chat"
    session.updated_at = timezone.now()
    session.save(update_fields=["title", "updated_at"])
    return assistant_msg
