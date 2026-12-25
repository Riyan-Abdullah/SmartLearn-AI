"""
Explicit bounded Gemini function-calling execution loop for SmartLearn AI Phase 6.

Never trusts LLM-supplied student IDs, enforces MAX_AGENT_STEPS, logs every tool
call in AgentToolCall, and never creates fake study plans on API failures.
"""

from django.conf import settings
from django.utils import timezone

from genai_assistant.services.base_provider import AIProviderError
from genai_assistant.services.factory import get_ai_provider
from study_agent.models import AgentSession
from .tool_executor import execute_tool_call
from .tools import build_gemini_tool_declarations

MAX_AGENT_STEPS = 8


def _build_system_instruction(session: AgentSession) -> str:
    lang_note = (
        "Write the final summary in clear, natural **Roman Urdu** (technical terms in English are fine)."
        if session.language == AgentSession.Language.ROMAN_URDU
        else "Write the final summary clearly in **English**."
    )
    return (
        "You are the SmartLearn AI Study Planner Agent.\n"
        "You have 6 real tools connected to the university platform. Follow this disciplined workflow:\n"
        "1. Call `analyze_academic_performance` to read the student's real records.\n"
        "2. Call `assess_ml_academic_risk` to obtain the existing trained ML model's estimate.\n"
        "3. Call `identify_weak_topics` to gather honest focus signals (never invent subject grades).\n"
        "4. Call `create_study_plan` ONCE to persist a realistic daily plan respecting "
        f"`plan_days={session.plan_days}` and `available_hours_per_day={session.available_hours_per_day}`.\n"
        "5. Call `recommend_learning_resources` to attach verified SmartLearn AI tools.\n"
        "6. Optionally call `track_progress` to confirm initial completion status.\n"
        "7. After completing tool calls, write a clear, encouraging final Markdown summary "
        "grounded strictly in the tool outputs.\n\n"
        "Strict Honesty Rules:\n"
        "- Never invent grades, ML scores, risk probabilities, or external URLs.\n"
        "- If no academic record or period grades exist, state that honestly and build the plan around "
        "the student's stated goal and target subjects.\n"
        "- ML risk outputs are estimates, not guarantees.\n"
        "- Never claim you marked tasks completed or skipped.\n"
        f"- {lang_note}"
    )


def run_agent_session(session: AgentSession, provider=None) -> AgentSession:
    """
    Execute the bounded multi-step tool-calling loop for `session`.

    Accepts an optional `provider` injection for deterministic mocked unit tests.
    """
    from google.genai import types

    max_steps = int(getattr(settings, "AGENT_MAX_STEPS", MAX_AGENT_STEPS))
    context = {
        "actor": session.initiated_by,
        "student": session.student,
        "session": session,
    }

    try:
        active_provider = provider if provider is not None else get_ai_provider()
        if not hasattr(active_provider, "generate_step_with_tools"):
            raise AIProviderError("The configured AI provider does not support tool calling.")

        tool_declarations = build_gemini_tool_declarations()
        system_instruction = _build_system_instruction(session)

        user_prompt = (
            f"Create a personalized study plan for this student.\n"
            f"- Goal: {session.goal}\n"
            f"- User-stated subjects/topics: {session.target_subjects or 'None specified'}\n"
            f"- Plan duration: {session.plan_days} day(s)\n"
            f"- Available study time per day: {session.available_hours_per_day} hour(s)"
        )
        contents = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_prompt)],
            )
        ]

        final_text = ""
        steps_executed = 0

        for step in range(1, max_steps + 1):
            steps_executed = step
            step_res = active_provider.generate_step_with_tools(
                contents=contents,
                tool_declarations=tool_declarations,
                system_instruction=system_instruction,
                temperature=0.25,
            )
            session.model_name = step_res.get("model_name", session.model_name)
            fn_calls = step_res.get("function_calls") or []

            if not fn_calls:
                final_text = (step_res.get("text") or "").strip()
                break

            # Append Gemini's exact Content turn (preserves thought signatures if present)
            raw_content = step_res.get("raw_content")
            if raw_content is not None:
                contents.append(raw_content)

            # Execute every emitted tool call server-side with strict context & audit logging
            response_parts = []
            for call in fn_calls:
                tool_name = call["name"]
                tool_args = call.get("args") or {}
                output = execute_tool_call(
                    context=context,
                    step_number=step,
                    tool_name=tool_name,
                    raw_args=tool_args,
                )
                response_parts.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response={"result": output},
                    )
                )

            contents.append(types.Content(role="user", parts=response_parts))

        if not final_text and steps_executed >= max_steps:
            raise AIProviderError(
                "The study planner reached its maximum reasoning steps without finishing. "
                "Please try again with a simpler goal."
            )

        session.status = AgentSession.Status.COMPLETED
        session.final_summary = final_text or "Study plan generated successfully."
        session.total_steps = steps_executed
        session.error_message = ""
        session.completed_at = timezone.now()
        session.save()
        return session

    except AIProviderError as exc:
        session.status = AgentSession.Status.FAILED
        session.error_message = exc.user_message[:255]
        session.completed_at = timezone.now()
        session.save()
        return session
    except Exception:
        session.status = AgentSession.Status.FAILED
        session.error_message = "The study planner could not complete this request right now."
        session.completed_at = timezone.now()
        session.save()
        return session
