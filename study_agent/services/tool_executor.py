"""
Safe server-side tool dispatcher with strict allowlisting, argument scrubbing,
timing, and auditable `AgentToolCall` persistence.
"""

import logging
import time

from study_agent.models import AgentToolCall
from .tools import TOOL_REGISTRY

logger = logging.getLogger(__name__)

# Arguments that MUST NEVER be accepted from an LLM output
FORBIDDEN_ARG_KEYS = {"student_id", "user_id", "teacher_id", "owner_id", "role", "is_staff"}


def _sanitize_args(raw_args: dict) -> dict:
    """Strip any forbidden identity/authorization keys before execution or logging."""
    if not isinstance(raw_args, dict):
        return {}
    return {k: v for k, v in raw_args.items() if k not in FORBIDDEN_ARG_KEYS}


def execute_tool_call(context: dict, step_number: int, tool_name: str, raw_args: dict) -> dict:
    """
    Validate and execute a single allowlisted agent tool, recording an audit row.

    Logs only tool name, status, and duration — never API keys or private student records.
    """
    session = context["session"]
    safe_args = _sanitize_args(raw_args)
    start = time.monotonic()

    tool_fn = TOOL_REGISTRY.get(tool_name)
    if tool_fn is None:
        elapsed_ms = int((time.monotonic() - start) * 1000)
        error_msg = f"Tool '{tool_name[:60]}' is not allowed."
        AgentToolCall.objects.create(
            session=session,
            step_number=step_number,
            tool_name=tool_name[:80],
            input_args=safe_args,
            output_payload={"error": error_msg},
            status=AgentToolCall.Status.ERROR,
            execution_ms=elapsed_ms,
            error_message=error_msg,
        )
        logger.warning("Blocked disallowed agent tool request: %s", tool_name[:60])
        return {"error": error_msg}

    try:
        output = tool_fn(context=context, args=safe_args)
        elapsed_ms = int((time.monotonic() - start) * 1000)
        AgentToolCall.objects.create(
            session=session,
            step_number=step_number,
            tool_name=tool_name,
            input_args=safe_args,
            output_payload=output,
            status=AgentToolCall.Status.SUCCESS,
            execution_ms=elapsed_ms,
        )
        logger.info("Agent tool '%s' succeeded in %dms.", tool_name, elapsed_ms)
        return output
    except Exception:
        elapsed_ms = int((time.monotonic() - start) * 1000)
        error_msg = "Tool execution failed due to an internal error."
        AgentToolCall.objects.create(
            session=session,
            step_number=step_number,
            tool_name=tool_name,
            input_args=safe_args,
            output_payload={"error": error_msg},
            status=AgentToolCall.Status.ERROR,
            execution_ms=elapsed_ms,
            error_message=error_msg,
        )
        logger.exception("Agent tool '%s' failed.", tool_name)
        return {"error": error_msg}
