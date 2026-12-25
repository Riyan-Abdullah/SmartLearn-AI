"""
Automated tests for SmartLearn AI Phase 5 (Generative AI).

All external LLM API calls are mocked so unit tests are fast, deterministic,
and never spend API credits. Live API verification is executed separately.
"""

import json
from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from .models import ChatMessage, ChatSession, GeneratedContent
from .services.base_provider import (
    AIMissingKeyError,
    AIProviderError,
    AIRateLimitError,
    AIResponse,
    AITimeoutError,
)
from .services.gemini_provider import GeminiProvider
from .services.rendering import render_safe_markdown


class GenAIAssistantTests(TestCase):
    """Covers all 5 features, RBAC, validation, error handling, and XSS safety."""

    def setUp(self):
        self.pw = "SafePassword!2026"
        self.student_a = CustomUser.objects.create_user(
            username="ai_student_a",
            email="ai_a@smartlearn.edu",
            password=self.pw,
            first_name="Hina",
            last_name="Raza",
            role=CustomUser.Role.STUDENT,
        )
        self.student_b = CustomUser.objects.create_user(
            username="ai_student_b",
            email="ai_b@smartlearn.edu",
            password=self.pw,
            first_name="Zain",
            last_name="Malik",
            role=CustomUser.Role.STUDENT,
        )
        self.teacher_ok = CustomUser.objects.create_user(
            username="ai_teacher_ok",
            email="ai_t@smartlearn.edu",
            password=self.pw,
            first_name="Farah",
            last_name="Syed",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
        )
        self.teacher_pending = CustomUser.objects.create_user(
            username="ai_teacher_p",
            email="ai_tp@smartlearn.edu",
            password=self.pw,
            first_name="Pending",
            last_name="Educator",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.PENDING,
        )

    def _mock_provider(self, text="## Test Output\nGenerated ok.", is_configured=True):
        provider = MagicMock()
        provider.provider_name = "gemini"
        provider.model_name = "gemini-2.5-flash"
        provider.is_configured.return_value = is_configured
        provider.generate.return_value = AIResponse(
            text=text, provider_name="gemini", model_name="gemini-2.5-flash"
        )
        provider.chat.return_value = AIResponse(
            text=text, provider_name="gemini", model_name="gemini-2.5-flash"
        )
        return provider

    # 1. Missing API key raises clean AIMissingKeyError without fake output
    def test_missing_api_key_handled_safely(self):
        provider = GeminiProvider(api_key="", model_name="gemini-2.5-flash")
        self.assertFalse(provider.is_configured())
        with self.assertRaises(AIMissingKeyError):
            provider.generate("Hello")

    # 2. Provider error mapping (rate limit, timeout, auth)
    def test_provider_exception_mapping(self):
        provider = GeminiProvider(api_key="dummy-not-real", model_name="gemini-2.5-flash")
        self.assertIsInstance(provider._map_exception(Exception("429 RESOURCE_EXHAUSTED")), AIRateLimitError)
        self.assertIsInstance(provider._map_exception(TimeoutError("Request timed out")), AITimeoutError)
        auth_err = provider._map_exception(Exception("401 UNAUTHENTICATED invalid api_key"))
        self.assertIsInstance(auth_err, AIProviderError)
        self.assertNotIn("dummy-not-real", auth_err.user_message)

    # 3. Notes generator persists output safely
    @patch("genai_assistant.services.ai_service.get_ai_provider")
    def test_notes_generator_creates_record(self, mock_get):
        mock_get.return_value = self._mock_provider("# Gradient Descent\n## Key Definitions\n- Slope")
        self.client.force_login(self.student_a)
        resp = self.client.post(
            reverse("genai:notes"),
            {"topic": "Gradient Descent", "level": "Undergraduate", "language": "ENGLISH"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(GeneratedContent.objects.count(), 1)
        obj = GeneratedContent.objects.first()
        self.assertEqual(obj.feature_type, GeneratedContent.FeatureType.NOTES)
        self.assertEqual(obj.user, self.student_a)
        self.assertContains(resp, "Gradient Descent")

    # 4. MCQ generator validates strict 4-option JSON schema
    @patch("genai_assistant.services.ai_service.get_ai_provider")
    def test_mcq_generator_valid_and_malformed_json(self, mock_get):
        valid_json = json.dumps({
            "topic": "Python Lists",
            "questions": [
                {
                    "question": "Which method adds one item to the end of a list?",
                    "options": {"A": "append()", "B": "add()", "C": "push()", "D": "insertEnd()"},
                    "correct_option": "A",
                    "explanation": "append() inserts one element at the end of a Python list.",
                }
            ],
        })
        mock_get.return_value = self._mock_provider(valid_json)
        self.client.force_login(self.student_a)
        ok_resp = self.client.post(
            reverse("genai:mcqs"),
            {"topic": "Python Lists", "question_count": 1, "difficulty": "EASY", "language": "ENGLISH"},
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertContains(ok_resp, "append()")
        self.assertEqual(GeneratedContent.objects.filter(feature_type="MCQ").count(), 1)

        # Malformed JSON must show user-friendly error and NOT save fake record
        mock_get.return_value = self._mock_provider("not json at all")
        bad_resp = self.client.post(
            reverse("genai:mcqs"),
            {"topic": "Python Lists", "question_count": 1, "difficulty": "EASY", "language": "ENGLISH"},
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, "Could not parse valid MCQ JSON")
        self.assertEqual(GeneratedContent.objects.filter(feature_type="MCQ").count(), 1)

    # 5. Topic explainer supports Roman Urdu
    @patch("genai_assistant.services.ai_service.get_ai_provider")
    def test_topic_explainer_roman_urdu(self, mock_get):
        provider = self._mock_provider("## Simple Explanation\nRecursion ek function hai jo khud ko call karta hai.")
        mock_get.return_value = provider
        self.client.force_login(self.student_a)
        resp = self.client.post(
            reverse("genai:explainer"),
            {"topic": "Recursion", "level": "Beginner / High School", "language": "ROMAN_URDU"},
        )
        self.assertEqual(resp.status_code, 200)
        called_prompt = provider.generate.call_args.kwargs["prompt"]
        self.assertIn("Roman Urdu", called_prompt)
        self.assertContains(resp, "khud ko call karta hai")

    # 6. Summarizer rejects too-short and too-long inputs
    @patch("genai_assistant.services.ai_service.get_ai_provider")
    def test_summarizer_input_length_validation(self, mock_get):
        mock_get.return_value = self._mock_provider("- Key takeaway")
        self.client.force_login(self.student_a)

        short_resp = self.client.post(
            reverse("genai:summarizer"),
            {"source_text": "Too short.", "style": "BULLETS", "language": "ENGLISH"},
        )
        self.assertEqual(short_resp.status_code, 200)
        self.assertIn("source_text", short_resp.context["form"].errors)

        long_resp = self.client.post(
            reverse("genai:summarizer"),
            {"source_text": "A" * 12050, "style": "BULLETS", "language": "ENGLISH"},
        )
        self.assertEqual(long_resp.status_code, 200)
        self.assertIn("source_text", long_resp.context["form"].errors)

        valid_resp = self.client.post(
            reverse("genai:summarizer"),
            {"title": "Test Note", "source_text": "Machine learning studies algorithms that learn patterns from data. " * 3, "style": "BULLETS", "language": "ENGLISH"},
        )
        self.assertEqual(valid_resp.status_code, 200)
        self.assertEqual(GeneratedContent.objects.filter(feature_type="SUMMARY").count(), 1)

    # 7. Chatbot preserves multi-turn context across messages
    @patch("genai_assistant.services.ai_service.get_ai_provider")
    def test_chatbot_maintains_conversation_context(self, mock_get):
        provider = self._mock_provider("A neural network is inspired by interconnected neurons.")
        mock_get.return_value = provider
        self.client.force_login(self.student_a)

        session = ChatSession.objects.create(user=self.student_a, language="ENGLISH")
        url = reverse("genai:chat_session", kwargs={"pk": session.pk})

        self.client.post(url, {"message": "What is a neural network?"})
        self.assertEqual(ChatMessage.objects.filter(session=session).count(), 2)

        provider.chat.return_value = AIResponse(
            text="Weights control the strength of signals between neurons.",
            provider_name="gemini",
            model_name="gemini-2.5-flash",
        )
        self.client.post(url, {"message": "What are its weights?"})

        second_history = provider.chat.call_args.kwargs["history"]
        self.assertEqual(len(second_history), 3)
        self.assertEqual(second_history[0]["content"], "What is a neural network?")
        self.assertEqual(second_history[1]["role"], "assistant")
        self.assertEqual(second_history[2]["content"], "What are its weights?")

    # 8. Strict RBAC & ownership enforcement
    def test_rbac_and_ownership_enforcement(self):
        # Anonymous redirected
        self.assertRedirects(self.client.get(reverse("genai:hub")), reverse("accounts:login"))

        # Unapproved teacher redirected to approval pending
        self.client.force_login(self.teacher_pending)
        self.assertRedirects(self.client.get(reverse("genai:hub")), reverse("accounts:approval_pending"))

        # Approved teacher CAN access hub
        self.client.force_login(self.teacher_ok)
        self.assertEqual(self.client.get(reverse("genai:hub")).status_code, 200)

        # Cross-user access denied (403)
        item = GeneratedContent.objects.create(
            user=self.student_a,
            feature_type="NOTES",
            title="Private Note",
            input_text="x",
            output_text="y",
        )
        chat = ChatSession.objects.create(user=self.student_a, title="Private Chat")

        self.client.force_login(self.student_b)
        self.assertEqual(self.client.get(reverse("genai:detail", kwargs={"pk": item.pk})).status_code, 403)
        self.assertEqual(self.client.post(reverse("genai:delete", kwargs={"pk": item.pk})).status_code, 403)
        self.assertEqual(self.client.get(reverse("genai:chat_session", kwargs={"pk": chat.pk})).status_code, 403)
        self.assertEqual(self.client.post(reverse("genai:chat_delete", kwargs={"pk": chat.pk})).status_code, 403)

    # 9. POST-only delete works for owner
    def test_owner_delete_requires_post(self):
        item = GeneratedContent.objects.create(
            user=self.student_a, feature_type="NOTES", title="Delete Me", input_text="x", output_text="y"
        )
        self.client.force_login(self.student_a)
        self.assertEqual(self.client.get(reverse("genai:delete", kwargs={"pk": item.pk})).status_code, 405)
        self.assertRedirects(
            self.client.post(reverse("genai:delete", kwargs={"pk": item.pk})),
            reverse("genai:history"),
        )
        self.assertFalse(GeneratedContent.objects.filter(pk=item.pk).exists())

    # 10. XSS sanitization strips malicious script/event tags from LLM output
    def test_xss_sanitization_strips_scripts(self):
        dirty = '# Safe Title\n<script>alert("xss")</script>\n<img src=x onerror=alert(1)>'
        cleaned = render_safe_markdown(dirty)
        self.assertIn("<h1>Safe Title</h1>", cleaned)
        self.assertNotIn("<script", cleaned)
        self.assertNotIn("onerror", cleaned)
        self.assertNotIn("<img", cleaned)
