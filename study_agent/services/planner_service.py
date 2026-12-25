"""High-level orchestration helpers for creating sessions & student-only task updates."""

from django.core.exceptions import PermissionDenied
from django.utils import timezone

from study_agent.models import AgentSession, StudyTask
from .agent_runner import run_agent_session
from .permissions import is_teacher_authorized_for_student


def start_planning_session(
    actor,
    student,
    goal: str,
    target_subjects: str = "",
    available_hours_per_day=2.0,
    plan_days: int = 7,
    language: str = "ENGLISH",
    provider=None,
) -> AgentSession:
    """Authorize actor -> student relationship, create AgentSession, and run agent."""
    if actor.is_student:
        if actor.pk != student.pk:
            raise PermissionDenied("Students can only generate study plans for themselves.")
    elif actor.is_teacher:
        if not is_teacher_authorized_for_student(actor, student):
            raise PermissionDenied("You are not authorized to generate a plan for this student.")
    else:
        raise PermissionDenied("Your account cannot run the study planner agent.")

    session = AgentSession.objects.create(
        student=student,
        initiated_by=actor,
        goal=goal.strip(),
        target_subjects=target_subjects.strip(),
        available_hours_per_day=available_hours_per_day,
        plan_days=plan_days,
        language=language,
        status=AgentSession.Status.RUNNING,
    )
    return run_agent_session(session, provider=provider)


def update_task_status_by_student(actor, task: StudyTask, new_status: str) -> StudyTask:
    """
    Explicit student-only task completion/update control.

    Mandatory security rule: neither the LLM nor another user may mark a
    student's task COMPLETED or SKIPPED without explicit owning-student action.
    """
    if not actor.is_student or task.plan.student_id != actor.pk:
        raise PermissionDenied("Only the owning student can update study task status.")

    valid_statuses = {choice[0] for choice in StudyTask.Status.choices}
    if new_status not in valid_statuses:
        raise ValueError("Invalid task status.")

    task.status = new_status
    task.completed_at = timezone.now() if new_status == StudyTask.Status.COMPLETED else None
    task.save(update_fields=["status", "completed_at", "updated_at"])
    return task
