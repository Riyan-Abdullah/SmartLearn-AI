"""
Automated tests for SmartLearn AI Phase 6 (Agentic AI Study Planner).

Tests verify REAL Python tool execution, Gemini manual function-calling loop,
atomic DB transactions, duplicate-plan guard, read-only progress tool,
prompt-injection defense, explicit student-only task updates, RBAC, and errors.
"""

from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicRecord
from accounts.models import CustomUser
from genai_assistant.services.base_provider import AIRateLimitError, AITimeoutError
from .models import AgentSession, AgentToolCall, StudyPlan, StudyTask
from .services.planner_service import start_planning_session
from .services.tool_executor import execute_tool_call
from .services.tools import tool_assess_ml_academic_risk, tool_track_progress


class ScriptedToolProvider:
    """Deterministic fake Gemini provider returning scripted tool-calling steps."""

    def __init__(self, steps):
        self._steps = list(steps)
        self._idx = 0

    def generate_step_with_tools(self, contents, tool_declarations, system_instruction=None, temperature=0.25):
        if self._idx >= len(self._steps):
            return {"text": "Finished.", "function_calls": [], "raw_content": None, "model_name": "gemini-2.5-flash"}
        item = self._steps[self._idx]
        self._idx += 1
        if isinstance(item, Exception):
            raise item
        return item


class StudyAgentTests(TestCase):
    """Covers all Phase 6 functionality, security, and RBAC guarantees."""

    def setUp(self):
        self.pw = "SafePassword!2026"
        self.student_a = CustomUser.objects.create_user(
            username="ag_student_a",
            email="ag_a@smartlearn.edu",
            password=self.pw,
            first_name="Sana",
            last_name="Tariq",
            role=CustomUser.Role.STUDENT,
        )
        self.student_b = CustomUser.objects.create_user(
            username="ag_student_b",
            email="ag_b@smartlearn.edu",
            password=self.pw,
            first_name="Bilal",
            last_name="Khan",
            role=CustomUser.Role.STUDENT,
        )
        self.teacher_ok = CustomUser.objects.create_user(
            username="ag_teacher_ok",
            email="ag_t1@smartlearn.edu",
            password=self.pw,
            first_name="Ayesha",
            last_name="Noor",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
        )
        self.teacher_other = CustomUser.objects.create_user(
            username="ag_teacher_other",
            email="ag_t2@smartlearn.edu",
            password=self.pw,
            first_name="Faisal",
            last_name="Ali",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
        )
        self.teacher_pending = CustomUser.objects.create_user(
            username="ag_teacher_p",
            email="ag_tp@smartlearn.edu",
            password=self.pw,
            first_name="Pending",
            last_name="Teacher",
            role=CustomUser.Role.TEACHER,
            teacher_approval_status=CustomUser.ApprovalStatus.PENDING,
        )
        self.record_a = AcademicRecord.objects.create(
            student=self.student_a,
            teacher=self.teacher_ok,
            study_time_category=2,
            study_hours_per_week=4.0,
            attendance_percentage=72.0,
            assignment_score=65.0,
            absences=8,
            past_failures=1,
            first_period_grade=9.0,
            second_period_grade=8.5,
            notes="Needs stronger focus on algebra fundamentals.",
        )

    def _sample_scripted_steps(self, tamper_student_id=None):
        analyze_args = {"student_id": tamper_student_id} if tamper_student_id else {}
        return [
            {
                "text": "",
                "function_calls": [
                    {"name": "analyze_academic_performance", "args": analyze_args},
                    {"name": "assess_ml_academic_risk", "args": analyze_args},
                    {"name": "identify_weak_topics", "args": {}},
                ],
                "raw_content": None,
                "model_name": "gemini-2.5-flash",
            },
            {
                "text": "",
                "function_calls": [
                    {
                        "name": "create_study_plan",
                        "args": {
                            "title": "7-Day Recovery Study Plan",
                            "summary": "Focus on fundamentals and daily practice.",
                            "focus_areas": ["Algebra fundamentals", "Attendance consistency"],
                            "tasks": [
                                {
                                    "day_number": 1,
                                    "subject_or_topic": "Algebra",
                                    "title": "Review linear equations",
                                    "description": "Work through 10 guided problems.",
                                    "estimated_minutes": 60,
                                    "priority": "HIGH",
                                },
                                {
                                    "day_number": 2,
                                    "subject_or_topic": "Practice",
                                    "title": "Attempt AI MCQs on algebra",
                                    "estimated_minutes": 45,
                                    "priority": "MEDIUM",
                                },
                            ],
                        },
                    },
                    {"name": "recommend_learning_resources", "args": {"topics": ["Algebra"]}},
                    {"name": "track_progress", "args": {}},
                ],
                "raw_content": None,
                "model_name": "gemini-2.5-flash",
            },
            {
                "text": "## Study Plan Ready\n<script>alert(1)</script>\nFollow Day 1 first.",
                "function_calls": [],
                "raw_content": None,
                "model_name": "gemini-2.5-flash",
            },
        ]

    # 1. Full multi-step tool calling + audit log + XSS stripping
    def test_full_agent_tool_calling_loop_and_audit_log(self):
        provider = ScriptedToolProvider(self._sample_scripted_steps())
        session = start_planning_session(
            actor=self.student_a,
            student=self.student_a,
            goal="Improve my math exam performance in 7 days",
            target_subjects="Algebra",
            available_hours_per_day=2.0,
            plan_days=7,
            provider=provider,
        )
        self.assertEqual(session.status, AgentSession.Status.COMPLETED)
        self.assertEqual(session.total_steps, 3)

        called_names = list(session.tool_calls.values_list("tool_name", flat=True))
        self.assertEqual(
            called_names,
            [
                "analyze_academic_performance",
                "assess_ml_academic_risk",
                "identify_weak_topics",
                "create_study_plan",
                "recommend_learning_resources",
                "track_progress",
            ],
        )
        self.assertTrue(all(tc.status == AgentToolCall.Status.SUCCESS for tc in session.tool_calls.all()))

        plan = StudyPlan.objects.get(session=session)
        self.assertEqual(plan.student, self.student_a)
        self.assertEqual(plan.tasks.count(), 2)
        self.assertEqual(len(plan.recommended_resources), 5)
        self.assertTrue(all(t.status == StudyTask.Status.TODO for t in plan.tasks.all()))

        # Ensure XSS is stripped in session detail template
        self.client.force_login(self.student_a)
        resp = self.client.get(reverse("study_agent:session_detail", kwargs={"pk": session.pk}))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "<script>")
        self.assertContains(resp, "Follow Day 1 first.")

    # 2. Prompt-injection test: LLM supplying another student_id is stripped & ignored
    def test_llm_student_id_tampering_ignored(self):
        provider = ScriptedToolProvider(self._sample_scripted_steps(tamper_student_id=self.student_b.pk))
        session = start_planning_session(
            actor=self.student_a,
            student=self.student_a,
            goal="Help me review weak topics safely",
            provider=provider,
        )
        tc = session.tool_calls.get(tool_name="analyze_academic_performance")
        self.assertNotIn("student_id", tc.input_args)
        self.assertTrue(tc.output_payload["has_records"])  # student_a has record; student_b does not!
        self.assertEqual(session.study_plan.student, self.student_a)

    # 3. Duplicate plan prevention in same session + disallowed tool blocked
    def test_duplicate_plan_guard_and_disallowed_tool(self):
        session = AgentSession.objects.create(
            student=self.student_a,
            initiated_by=self.student_a,
            goal="Check guards",
            plan_days=3,
            available_hours_per_day=2.0,
        )
        ctx = {"actor": self.student_a, "student": self.student_a, "session": session}
        bad = execute_tool_call(ctx, 1, "drop_database", {})
        self.assertIn("error", bad)
        self.assertEqual(AgentToolCall.objects.first().status, AgentToolCall.Status.ERROR)

        args = {"title": "Plan 1", "tasks": [{"day_number": 1, "subject_or_topic": "Math", "title": "Study", "estimated_minutes": 30, "priority": "HIGH"}]}
        first = execute_tool_call(ctx, 2, "create_study_plan", args)
        second = execute_tool_call(ctx, 3, "create_study_plan", args)
        self.assertTrue(first["created"])
        self.assertFalse(second["created"])
        self.assertEqual(second["reason"], "duplicate_plan_prevented")
        self.assertEqual(StudyPlan.objects.filter(session=session).count(), 1)

    # 4. Honest ML assessment with no record / missing grades
    def test_ml_risk_tool_no_record_honest(self):
        session = AgentSession.objects.create(student=self.student_b, initiated_by=self.student_b, goal="No record test")
        ctx = {"actor": self.student_b, "student": self.student_b, "session": session}
        res = tool_assess_ml_academic_risk(ctx, {})
        self.assertFalse(res["available"])
        self.assertEqual(res["reason"], "no_record")

        # Read-only progress tool returns honest empty state
        prog = tool_track_progress(ctx, {})
        self.assertFalse(prog["has_active_plan"])

    # 5. Explicit student-only task completion; teacher CANNOT mark tasks completed
    def test_task_status_update_student_only(self):
        provider = ScriptedToolProvider(self._sample_scripted_steps())
        session = start_planning_session(
            actor=self.teacher_ok, student=self.student_a, goal="Teacher plan for assigned student", provider=provider
        )
        plan = session.study_plan
        task = plan.tasks.first()
        url = reverse("study_agent:task_status", kwargs={"plan_id": plan.pk, "task_id": task.pk})

        # Teacher is FORBIDDEN from marking student task completed
        self.client.force_login(self.teacher_ok)
        self.assertEqual(self.client.post(url, {"status": "COMPLETED"}).status_code, 403)

        # Other student is FORBIDDEN
        self.client.force_login(self.student_b)
        self.assertEqual(self.client.post(url, {"status": "COMPLETED"}).status_code, 403)

        # Owning student SUCCEEDS
        self.client.force_login(self.student_a)
        resp = self.client.post(url, {"status": "COMPLETED"})
        self.assertRedirects(resp, reverse("study_agent:plan_detail", kwargs={"pk": plan.pk}))
        task.refresh_from_db()
        self.assertEqual(task.status, StudyTask.Status.COMPLETED)
        self.assertIsNotNone(task.completed_at)
        self.assertEqual(plan.completion_percentage, 50)

    # 6. Strict RBAC on hub, session, plan, and teacher-student assignment
    def test_rbac_and_teacher_assignment_enforcement(self):
        provider = ScriptedToolProvider(self._sample_scripted_steps())
        session = start_planning_session(actor=self.student_a, student=self.student_a, goal="My plan", provider=provider)
        plan = session.study_plan

        # Anonymous redirected
        self.assertRedirects(self.client.get(reverse("study_agent:hub")), reverse("accounts:login"))
        # Unapproved teacher redirected
        self.client.force_login(self.teacher_pending)
        self.assertRedirects(self.client.get(reverse("study_agent:hub")), reverse("accounts:approval_pending"))
        # Unrelated approved teacher cannot view or initiate plan for student_a
        self.client.force_login(self.teacher_other)
        self.assertEqual(self.client.get(reverse("study_agent:plan_detail", kwargs={"pk": plan.pk})).status_code, 403)
        self.assertEqual(self.client.get(reverse("study_agent:session_detail", kwargs={"pk": session.pk})).status_code, 403)
        with self.assertRaises(PermissionDenied):
            start_planning_session(actor=self.teacher_other, student=self.student_a, goal="Unauthorized", provider=provider)
        # Assigned approved teacher CAN view
        self.client.force_login(self.teacher_ok)
        self.assertEqual(self.client.get(reverse("study_agent:plan_detail", kwargs={"pk": plan.pk})).status_code, 200)

    # 7. Error handling (rate limit, timeout, runaway step loop) creates zero fake plans
    def test_provider_errors_and_max_step_guard(self):
        for err in (AIRateLimitError(), AITimeoutError()):
            sess = start_planning_session(
                actor=self.student_a,
                student=self.student_a,
                goal="Error test",
                provider=ScriptedToolProvider([err]),
            )
            self.assertEqual(sess.status, AgentSession.Status.FAILED)
            self.assertTrue(bool(sess.error_message))
            self.assertFalse(StudyPlan.objects.filter(session=sess).exists())

        # Infinite tool-call loop stops at AGENT_MAX_STEPS (8)
        loop_step = {
            "text": "",
            "function_calls": [{"name": "track_progress", "args": {}}],
            "raw_content": None,
            "model_name": "gemini-2.5-flash",
        }
        sess_loop = start_planning_session(
            actor=self.student_a,
            student=self.student_a,
            goal="Loop guard test",
            provider=ScriptedToolProvider([loop_step] * 20),
        )
        self.assertEqual(sess_loop.status, AgentSession.Status.FAILED)
        self.assertEqual(sess_loop.tool_calls.count(), 8)
