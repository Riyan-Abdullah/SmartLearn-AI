"""
Six real Python tools + Gemini FunctionDeclaration schemas for SmartLearn AI Phase 6.

Mandatory security & accuracy guarantees:
1. Every tool runs ONLY with server-authorized `context["student"]` — never accepts
   LLM-supplied `student_id` or `user_id`.
2. `assess_ml_academic_risk` uses `academics.services.ml_service.predict_for_record()`
   and existing `model_metadata.json` verbatim — zero invented risk thresholds.
3. `create_study_plan` validates every task server-side and saves `StudyPlan` +
   `StudyTask` atomically inside `transaction.atomic()`, max 1 plan per session.
4. `track_progress` is strictly READ-ONLY — the LLM can never mark a task
   COMPLETED or SKIPPED without explicit student authorization.
5. `recommend_learning_resources` recommends verified internal SmartLearn AI Phase 5
   tools and proven study techniques — never fabricates external URLs.
"""

from datetime import date
from typing import Any, Dict, List

from django.db import transaction

from academics.models import AcademicRecord
from academics.services.ml_service import get_model_metadata, predict_for_record
from study_agent.models import StudyPlan, StudyTask

MAX_TASKS_PER_PLAN = 42
VALID_PRIORITIES = {"HIGH", "MEDIUM", "LOW"}


# ---------------------------------------------------------------------------
# 1. Academic Performance Analyzer
# ---------------------------------------------------------------------------
def tool_analyze_academic_performance(context: dict, args: dict) -> dict:
    """Retrieve and summarize real AcademicRecord rows for the authorized student."""
    student = context["student"]
    records = list(
        AcademicRecord.objects.filter(student=student).order_by("-updated_at", "-created_at")[:5]
    )
    if not records:
        return {
            "has_records": False,
            "record_count": 0,
            "message": "No academic records have been entered for this student yet.",
        }

    latest = records[0]
    history = [
        {
            "updated_date": rec.updated_at.strftime("%Y-%m-%d"),
            "first_period_grade_G1": float(rec.first_period_grade) if rec.first_period_grade is not None else None,
            "second_period_grade_G2": float(rec.second_period_grade) if rec.second_period_grade is not None else None,
            "attendance_percentage": float(rec.attendance_percentage),
            "assignment_score": float(rec.assignment_score),
            "absences": rec.absences,
            "past_failures": rec.past_failures,
            "study_time_category": rec.study_time_category,
            "study_hours_per_week": float(rec.study_hours_per_week) if rec.study_hours_per_week is not None else None,
        }
        for rec in records
    ]

    return {
        "has_records": True,
        "record_count": len(records),
        "latest_record": history[0],
        "has_teacher_notes": bool(latest.notes.strip()),
        "teacher_notes_excerpt": latest.notes.strip()[:300] if latest.notes.strip() else "",
        "recent_history": history,
    }


# ---------------------------------------------------------------------------
# 2. ML Risk Assessment Tool (existing trained models & metadata ONLY)
# ---------------------------------------------------------------------------
def tool_assess_ml_academic_risk(context: dict, args: dict) -> dict:
    """Call existing UCI-trained ML pipelines without altering thresholds or metadata."""
    student = context["student"]
    latest = (
        AcademicRecord.objects.filter(student=student)
        .order_by("-updated_at", "-created_at")
        .first()
    )
    if latest is None:
        return {
            "available": False,
            "reason": "no_record",
            "message": "No academic record available for ML risk assessment.",
        }

    prediction = predict_for_record(latest)
    metadata = get_model_metadata() or {}
    return {
        "available": bool(prediction.get("available")),
        "reason": prediction.get("reason", ""),
        "message": prediction.get("message", ""),
        "grade_estimate": prediction.get("grade"),
        "risk_assessment": prediction.get("risk"),
        "documented_categories": metadata.get("performance_categories", {}),
        "trained_features": metadata.get("feature_names", []),
        "disclaimer": prediction.get("disclaimer", ""),
    }


# ---------------------------------------------------------------------------
# 3. Weak Topic Identifier (honest signal-based, no fake subject grades)
# ---------------------------------------------------------------------------
def tool_identify_weak_topics(context: dict, args: dict) -> dict:
    """
    Identify focus areas honestly from:
    - Real AcademicRecord metrics (if present)
    - Teacher notes (if present)
    - User-stated target subjects/topics (if supplied)
    Clearly labels the source of every signal; never invents per-subject scores.
    """
    student = context["student"]
    session = context["session"]
    latest = (
        AcademicRecord.objects.filter(student=student)
        .order_by("-updated_at", "-created_at")
        .first()
    )

    signals: List[Dict[str, str]] = []
    if latest is not None:
        if latest.first_period_grade is not None and float(latest.first_period_grade) < 10:
            signals.append({"area": "Period 1 foundational mastery (G1 < 10/20)", "source": "academic_record"})
        if latest.second_period_grade is not None and float(latest.second_period_grade) < 10:
            signals.append({"area": "Period 2 core concepts (G2 < 10/20)", "source": "academic_record"})
        if (
            latest.first_period_grade is not None
            and latest.second_period_grade is not None
            and float(latest.second_period_grade) < float(latest.first_period_grade)
        ):
            signals.append({"area": "Declining trend from G1 to G2", "source": "academic_record"})
        if float(latest.attendance_percentage) < 75:
            signals.append({"area": "Attendance consistency (< 75%)", "source": "academic_record"})
        if float(latest.assignment_score) < 70:
            signals.append({"area": "Assignment completion & accuracy (< 70%)", "source": "academic_record"})
        if latest.past_failures > 0:
            signals.append({"area": f"Revision of previously failed coursework (past failures: {latest.past_failures})", "source": "academic_record"})
        if latest.study_time_category == 1:
            signals.append({"area": "Low weekly study time category (< 2 hrs/week)", "source": "academic_record"})
        if latest.notes.strip():
            signals.append({"area": f"Teacher note: {latest.notes.strip()[:200]}", "source": "teacher_notes"})

    user_subjects = [
        part.strip()
        for part in (session.target_subjects or "").split(",")
        if part.strip()
    ]
    for subj in user_subjects:
        signals.append({"area": subj, "source": "user_stated_topic"})

    return {
        "has_per_subject_grades": False,
        "note": (
            "SmartLearn AI AcademicRecord stores overall period grades (G1, G2), "
            "not separate per-subject scores. Signals below come strictly from "
            "real record indicators, teacher notes, and user-stated topics."
        ),
        "weak_signals": signals,
        "signal_count": len(signals),
    }


# ---------------------------------------------------------------------------
# 4. Study Plan Generator (atomic DB write, strict server validation)
# ---------------------------------------------------------------------------
def tool_create_study_plan(context: dict, args: dict) -> dict:
    """Validate LLM-proposed tasks strictly and persist StudyPlan + StudyTask atomically."""
    student = context["student"]
    actor = context["actor"]
    session = context["session"]

    # Prevent duplicate plans within a single agent session
    existing = StudyPlan.objects.filter(session=session).first()
    if existing is not None:
        return {
            "created": False,
            "reason": "duplicate_plan_prevented",
            "plan_id": existing.pk,
            "message": "A study plan was already created for this session.",
        }

    title = str(args.get("title", "")).strip()[:200]
    summary = str(args.get("summary", "")).strip()[:1500]
    raw_tasks = args.get("tasks")

    if not title:
        return {"created": False, "reason": "invalid_title", "message": "Study plan title is required."}
    if not isinstance(raw_tasks, list) or len(raw_tasks) == 0:
        return {"created": False, "reason": "invalid_tasks", "message": "At least one study task is required."}
    if len(raw_tasks) > MAX_TASKS_PER_PLAN:
        raw_tasks = raw_tasks[:MAX_TASKS_PER_PLAN]

    max_days = session.plan_days
    max_minutes_per_day = int(float(session.available_hours_per_day) * 60) + 15  # small rounding cushion

    validated_tasks = []
    daily_minutes = {}

    for idx, item in enumerate(raw_tasks, start=1):
        if not isinstance(item, dict):
            return {"created": False, "reason": "invalid_task_item", "message": f"Task #{idx} is malformed."}
        t_title = str(item.get("title", "")).strip()[:200]
        t_subject = str(item.get("subject_or_topic", "")).strip()[:120] or "General Study"
        t_desc = str(item.get("description", "")).strip()[:600]
        t_priority = str(item.get("priority", "MEDIUM")).strip().upper()
        if t_priority not in VALID_PRIORITIES:
            t_priority = "MEDIUM"

        try:
            day_num = int(item.get("day_number", 1))
            est_min = int(item.get("estimated_minutes", 45))
        except (TypeError, ValueError):
            return {"created": False, "reason": "invalid_task_numbers", "message": f"Task #{idx} has invalid day/minutes."}

        if not t_title:
            return {"created": False, "reason": "empty_task_title", "message": f"Task #{idx} is missing a title."}
        if not (1 <= day_num <= max_days):
            day_num = max(1, min(max_days, day_num))
        if not (10 <= est_min <= 360):
            est_min = max(10, min(360, est_min))

        # Cap per-day load to stay realistic for the student's stated hours/day
        if daily_minutes.get(day_num, 0) + est_min > max_minutes_per_day:
            remaining = max_minutes_per_day - daily_minutes.get(day_num, 0)
            if remaining < 10:
                continue
            est_min = remaining

        daily_minutes[day_num] = daily_minutes.get(day_num, 0) + est_min
        validated_tasks.append(
            StudyTask(
                day_number=day_num,
                subject_or_topic=t_subject,
                title=t_title,
                description=t_desc,
                estimated_minutes=est_min,
                priority=t_priority,
                status=StudyTask.Status.TODO,
            )
        )

    if not validated_tasks:
        return {"created": False, "reason": "no_valid_tasks", "message": "No valid tasks fit within the daily time budget."}

    focus_areas = args.get("focus_areas")
    clean_focus = (
        [str(x).strip()[:160] for x in focus_areas[:10] if str(x).strip()]
        if isinstance(focus_areas, list)
        else []
    )

    with transaction.atomic():
        StudyPlan.objects.filter(student=student, is_active=True).update(is_active=False)
        plan = StudyPlan.objects.create(
            student=student,
            created_by=actor,
            session=session,
            title=title,
            summary=summary,
            duration_days=max_days,
            start_date=date.today(),
            focus_areas=clean_focus,
            is_active=True,
        )
        for task in validated_tasks:
            task.plan = plan
        StudyTask.objects.bulk_create(validated_tasks)

    return {
        "created": True,
        "plan_id": plan.pk,
        "title": plan.title,
        "duration_days": plan.duration_days,
        "tasks_created": len(validated_tasks),
        "daily_minutes_scheduled": daily_minutes,
    }


# ---------------------------------------------------------------------------
# 5. Resource Recommendation Tool (verified SmartLearn AI tools only)
# ---------------------------------------------------------------------------
VERIFIED_INTERNAL_RESOURCES = {
    "notes": {
        "title": "AI Notes Generator",
        "url": "/ai/notes/",
        "best_for": "Building structured headings, definitions, and worked examples for weak concepts.",
    },
    "mcqs": {
        "title": "AI MCQ Generator",
        "url": "/ai/mcqs/",
        "best_for": "Active recall practice with 4 options, difficulty levels, and explanations.",
    },
    "explainer": {
        "title": "AI Topic Explainer (English & Roman Urdu)",
        "url": "/ai/explainer/",
        "best_for": "Beginner-friendly analogies when a topic feels confusing.",
    },
    "summarizer": {
        "title": "AI Summarizer",
        "url": "/ai/summarizer/",
        "best_for": "Condensing long lecture notes or textbook excerpts before exams.",
    },
    "chat": {
        "title": "AI Educational Chatbot",
        "url": "/ai/chat/",
        "best_for": "Asking multi-turn follow-up questions while working through practice problems.",
    },
    "handwriting": {
        "title": "Handwriting Recognition (Word OCR)",
        "url": "/handwriting/upload/",
        "best_for": "Digitizing single handwritten terms from study notes.",
    },
}


def tool_recommend_learning_resources(context: dict, args: dict) -> dict:
    """Attach verified SmartLearn AI tools and grounded study methods to the session's plan."""
    session = context["session"]
    raw_topics = args.get("topics")
    topics = (
        [str(t).strip()[:120] for t in raw_topics[:8] if str(t).strip()]
        if isinstance(raw_topics, list)
        else []
    )
    if not topics and session.target_subjects:
        topics = [t.strip()[:120] for t in session.target_subjects.split(",") if t.strip()][:8]

    recommendations = []
    for key in ("notes", "explainer", "mcqs", "summarizer", "chat"):
        item = dict(VERIFIED_INTERNAL_RESOURCES[key])
        if topics:
            item["suggested_topics"] = topics[:3]
        recommendations.append(item)

    plan = StudyPlan.objects.filter(session=session).first()
    if plan is not None:
        plan.recommended_resources = recommendations
        plan.save(update_fields=["recommended_resources", "updated_at"])

    return {
        "resource_count": len(recommendations),
        "source": "verified_smartlearn_internal_tools",
        "resources": recommendations,
        "attached_to_plan_id": plan.pk if plan else None,
    }


# ---------------------------------------------------------------------------
# 6. Progress Tracker (STRICTLY READ-ONLY for the agent!)
# ---------------------------------------------------------------------------
def tool_track_progress(context: dict, args: dict) -> dict:
    """
    Read real completion stats for the student's active study plan.

    IMPORTANT: Never modifies task status — students must explicitly authorize
    marking tasks COMPLETED or SKIPPED via the authenticated UI endpoint.
    """
    student = context["student"]
    plan = StudyPlan.objects.filter(student=student, is_active=True).first()
    if plan is None:
        return {
            "has_active_plan": False,
            "message": "No active study plan exists yet for this student.",
        }

    tasks = list(plan.tasks.all())
    by_status = {"TODO": 0, "IN_PROGRESS": 0, "COMPLETED": 0, "SKIPPED": 0}
    for t in tasks:
        by_status[t.status] = by_status.get(t.status, 0) + 1

    total = len(tasks)
    pct = round((by_status["COMPLETED"] / total) * 100) if total else 0
    return {
        "has_active_plan": True,
        "plan_id": plan.pk,
        "plan_title": plan.title,
        "total_tasks": total,
        "status_counts": by_status,
        "completion_percentage": pct,
        "read_only_notice": (
            "Task statuses can only be changed directly by the owning student in the UI."
        ),
    }


# Strict allowlist registry mapping Gemini tool name -> real Python function
TOOL_REGISTRY = {
    "analyze_academic_performance": tool_analyze_academic_performance,
    "assess_ml_academic_risk": tool_assess_ml_academic_risk,
    "identify_weak_topics": tool_identify_weak_topics,
    "create_study_plan": tool_create_study_plan,
    "recommend_learning_resources": tool_recommend_learning_resources,
    "track_progress": tool_track_progress,
}


def build_gemini_tool_declarations() -> list:
    """Build official `google.genai.types.FunctionDeclaration` objects for all 6 tools."""
    from google.genai import types

    return [
        types.FunctionDeclaration(
            name="analyze_academic_performance",
            description=(
                "Retrieve and analyze the authorized student's real academic records "
                "(period grades G1/G2, attendance, assignments, absences, failures, study time). "
                "Takes no parameters; student identity is bound securely by the server."
            ),
            parameters=types.Schema(type="OBJECT", properties={}),
        ),
        types.FunctionDeclaration(
            name="assess_ml_academic_risk",
            description=(
                "Run the existing trained UCI Math ML models on the student's latest academic "
                "record to estimate final grade G3, performance category, and at-risk status."
            ),
            parameters=types.Schema(type="OBJECT", properties={}),
        ),
        types.FunctionDeclaration(
            name="identify_weak_topics",
            description=(
                "Identify academic risk signals, teacher note areas, and user-stated focus "
                "topics for the authorized student without fabricating subject scores."
            ),
            parameters=types.Schema(type="OBJECT", properties={}),
        ),
        types.FunctionDeclaration(
            name="create_study_plan",
            description=(
                "Persist a personalized daily/weekly StudyPlan and validated StudyTask rows "
                "atomically in the database. Call ONLY once after analyzing the student's data."
            ),
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "title": types.Schema(type="STRING", description="Short title for the study plan."),
                    "summary": types.Schema(type="STRING", description="Brief overview of the strategy."),
                    "focus_areas": types.Schema(
                        type="ARRAY",
                        items=types.Schema(type="STRING"),
                        description="Key focus areas grounded in tool outputs.",
                    ),
                    "tasks": types.Schema(
                        type="ARRAY",
                        description="Ordered list of daily actionable study tasks.",
                        items=types.Schema(
                            type="OBJECT",
                            properties={
                                "day_number": types.Schema(type="INTEGER", description="Day index (1 to plan_days)."),
                                "subject_or_topic": types.Schema(type="STRING"),
                                "title": types.Schema(type="STRING"),
                                "description": types.Schema(type="STRING"),
                                "estimated_minutes": types.Schema(type="INTEGER", description="10 to 360 minutes."),
                                "priority": types.Schema(
                                    type="STRING",
                                    enum=["HIGH", "MEDIUM", "LOW"],
                                ),
                            },
                            required=["day_number", "subject_or_topic", "title", "estimated_minutes", "priority"],
                        ),
                    ),
                },
                required=["title", "tasks"],
            ),
        ),
        types.FunctionDeclaration(
            name="recommend_learning_resources",
            description=(
                "Attach verified internal SmartLearn AI study tools (Notes, Explainer, MCQs, "
                "Summarizer, Chatbot) to the newly created StudyPlan."
            ),
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "topics": types.Schema(
                        type="ARRAY",
                        items=types.Schema(type="STRING"),
                        description="Topics the student should study using these tools.",
                    ),
                },
            ),
        ),
        types.FunctionDeclaration(
            name="track_progress",
            description=(
                "Read-only check of the authorized student's active study plan progress "
                "(total tasks, completed count, completion percentage)."
            ),
            parameters=types.Schema(type="OBJECT", properties={}),
        ),
    ]
