"""
Views for SmartLearn AI Phase 6 (Agentic AI Study Planner).

Enforces strict server-side ownership & authorization:
- Students: only their own sessions, plans, and explicit task status updates.
- Approved Teachers: only students assigned via `academics.AcademicRecord`.
  Teachers can generate/view plans for assigned students, NEVER mark tasks completed.
- Unapproved Teachers -> /approval-pending/; Anonymous -> /login/; Unauthorized -> HTTP 403.
"""

from collections import defaultdict
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from genai_assistant.services.factory import get_provider_status
from genai_assistant.views import ai_user_required
from .forms import StudyPlannerGoalForm
from .models import AgentSession, StudyPlan, StudyTask
from .services.permissions import (
    can_view_student_planning_data,
    get_authorized_students_for_teacher,
    is_teacher_authorized_for_student,
)
from .services.planner_service import start_planning_session, update_task_status_by_student


@ai_user_required
def agent_hub(request):
    """Central Agentic AI Study Planner hub with goal form, active plan, and session history."""
    user = request.user
    authorized_students = get_authorized_students_for_teacher(user) if user.is_approved_teacher else None

    if user.is_student:
        active_plan = StudyPlan.objects.filter(student=user, is_active=True).first()
        plans = StudyPlan.objects.filter(student=user).select_related("student")[:8]
        sessions = AgentSession.objects.filter(student=user).select_related("student")[:8]
    else:
        active_plan = None
        student_ids = authorized_students.values_list("pk", flat=True)
        plans = StudyPlan.objects.filter(student_id__in=student_ids).select_related("student")[:12]
        sessions = AgentSession.objects.filter(student_id__in=student_ids).select_related("student")[:12]

    if request.method == "POST":
        form = StudyPlannerGoalForm(
            request.POST, user=user, authorized_students_qs=authorized_students
        )
        if form.is_valid():
            target_student = form.cleaned_data["student"] if user.is_approved_teacher else user
            if user.is_approved_teacher and not is_teacher_authorized_for_student(user, target_student):
                raise PermissionDenied("You are not authorized for this student.")

            # Prevent duplicate concurrent runs for the same student
            running_exists = AgentSession.objects.filter(
                student=target_student, status=AgentSession.Status.RUNNING
            ).exists()
            if running_exists:
                messages.warning(
                    request,
                    "A study planning session is already running for this student. Please wait a moment.",
                )
            else:
                session = start_planning_session(
                    actor=user,
                    student=target_student,
                    goal=form.cleaned_data["goal"],
                    target_subjects=form.cleaned_data["target_subjects"],
                    available_hours_per_day=form.cleaned_data["available_hours_per_day"],
                    plan_days=form.cleaned_data["plan_days"],
                    language=form.cleaned_data["language"],
                )
                if session.status == AgentSession.Status.COMPLETED:
                    messages.success(request, "Your personalized study plan has been generated!")
                else:
                    messages.error(request, session.error_message or "Study planning failed.")
                return redirect("study_agent:session_detail", pk=session.pk)
    else:
        form = StudyPlannerGoalForm(user=user, authorized_students_qs=authorized_students)

    return render(
        request,
        "study_agent/hub.html",
        {
            "active_nav": "study_agent",
            "form": form,
            "active_plan": active_plan,
            "plans": plans,
            "sessions": sessions,
            "provider_status": get_provider_status(),
            "authorized_students_count": authorized_students.count() if authorized_students is not None else None,
        },
    )


@ai_user_required
def session_detail(request, pk):
    """Display an AgentSession's real auditable tool-call trace and final summary."""
    session = get_object_or_404(
        AgentSession.objects.select_related("student", "initiated_by"), pk=pk
    )
    if not can_view_student_planning_data(request.user, session.student):
        raise PermissionDenied("You do not have permission to view this agent session.")

    tool_calls = list(session.tool_calls.all())
    linked_plan = getattr(session, "study_plan", None)
    return render(
        request,
        "study_agent/session_detail.html",
        {
            "active_nav": "study_agent",
            "session": session,
            "tool_calls": tool_calls,
            "linked_plan": linked_plan,
        },
    )


@ai_user_required
def plan_detail(request, pk):
    """Display a StudyPlan grouped by day with student-only progress tracking controls."""
    plan = get_object_or_404(
        StudyPlan.objects.select_related("student", "created_by", "session"), pk=pk
    )
    if not can_view_student_planning_data(request.user, plan.student):
        raise PermissionDenied("You do not have permission to view this study plan.")

    tasks_by_day = defaultdict(list)
    for task in plan.tasks.all().order_by("day_number", "-priority", "pk"):
        tasks_by_day[task.day_number].append(task)

    grouped_days = sorted(tasks_by_day.items(), key=lambda pair: pair[0])
    is_owner_student = request.user.is_student and request.user.pk == plan.student_id

    return render(
        request,
        "study_agent/plan_detail.html",
        {
            "active_nav": "study_agent",
            "plan": plan,
            "grouped_days": grouped_days,
            "is_owner_student": is_owner_student,
            "status_choices": StudyTask.Status.choices,
        },
    )


@ai_user_required
@require_POST
def task_update_status(request, plan_id, task_id):
    """Explicit student-only endpoint to update a StudyTask's status."""
    plan = get_object_or_404(StudyPlan.objects.select_related("student"), pk=plan_id)
    task = get_object_or_404(StudyTask, pk=task_id, plan=plan)

    # Strict rule: ONLY the owning student may mark tasks completed/skipped/in-progress
    if not request.user.is_student or plan.student_id != request.user.pk:
        raise PermissionDenied("Only the owning student can update study task status.")

    new_status = request.POST.get("status", "").strip().upper()
    try:
        update_task_status_by_student(request.user, task, new_status)
        messages.success(request, f"Task updated to {task.get_status_display()}.")
    except ValueError:
        messages.error(request, "Invalid task status requested.")

    return redirect("study_agent:plan_detail", pk=plan.pk)


@ai_user_required
@require_POST
def plan_delete(request, pk):
    """Allow owning student or authorized creator teacher to delete a StudyPlan."""
    plan = get_object_or_404(StudyPlan.objects.select_related("student"), pk=pk)
    if request.user.is_student:
        if plan.student_id != request.user.pk:
            raise PermissionDenied("You can only delete your own study plans.")
    elif request.user.is_approved_teacher:
        if not is_teacher_authorized_for_student(request.user, plan.student):
            raise PermissionDenied("You are not authorized to delete this study plan.")
    else:
        raise PermissionDenied()

    plan.delete()
    messages.success(request, "Study plan deleted.")
    return redirect("study_agent:hub")
