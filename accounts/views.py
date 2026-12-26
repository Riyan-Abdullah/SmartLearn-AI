"""
Views for SmartLearn AI authentication, role-based dashboards, and profile management.
"""

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from academics.models import AcademicRecord
from academics.services.ml_service import predict_for_record
from genai_assistant.models import GeneratedContent
from handwriting.models import HandwritingSubmission
from study_agent.models import StudyPlan
from .decorators import (
    admin_required,
    approved_teacher_required,
    student_required,
    teacher_required,
)
from .forms import DirectPasswordResetForm, LoginForm, ProfileUpdateForm, RegistrationForm

User = get_user_model()

# Remember-me session duration (14 days in seconds)
REMEMBER_ME_EXPIRY_SECONDS = 60 * 60 * 24 * 14


def _redirect_for_user(user):
    """Send an authenticated user to the portal appropriate for their privileges and role."""
    if user.is_superuser or user.is_staff:
        return redirect("accounts:admin_dashboard")
    if user.is_student:
        return redirect("accounts:student_dashboard")
    if user.is_teacher:
        if user.is_approved_teacher:
            return redirect("accounts:teacher_dashboard")
        return redirect("accounts:approval_pending")
    return redirect("core:home")


def register_view(request):
    """Handle Student and Teacher account registration."""
    if request.user.is_authenticated:
        return _redirect_for_user(request.user)

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Automatically sign in with explicit authentication backend
            login(request, user, backend="accounts.backends.UsernameOrEmailBackend")
            if user.is_student:
                messages.success(
                    request,
                    f"Welcome to SmartLearn AI, {user.first_name}! Your student account is active.",
                )
                return redirect("accounts:student_dashboard")

            messages.info(
                request,
                "Your teacher account has been created and is pending administrator approval. "
                "You will gain full access to the Teacher Dashboard once approved.",
            )
            return redirect("accounts:approval_pending")
    else:
        form = RegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    """Authenticate a user using either username or email with secure session expiry."""
    if request.user.is_authenticated:
        return _redirect_for_user(request.user)

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data["identifier"]
            password = form.cleaned_data["password"]
            remember_me = form.cleaned_data["remember_me"]

            user = authenticate(request, username=identifier, password=password)
            if user is not None:
                login(request, user)
                if remember_me:
                    request.session.set_expiry(REMEMBER_ME_EXPIRY_SECONDS)
                else:
                    # Expire session when the browser closes
                    request.session.set_expiry(0)

                if user.is_teacher and not user.is_approved_teacher:
                    return redirect("accounts:approval_pending")

                messages.success(request, f"Welcome back, {user.display_name}!")
                return _redirect_for_user(user)

            # Avoid revealing whether the username/email exists
            form.add_error(
                None,
                "Invalid username/email or password. Please check your credentials and try again.",
            )
    else:
        form = LoginForm()

    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    """Sign the current user out via POST with CSRF protection only."""
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, "You have been signed out safely.")
    return redirect("accounts:login")


@login_required(login_url="accounts:login")
def dashboard_dispatch(request):
    """Route authenticated users from /dashboard/ to their role-specific dashboard."""
    return _redirect_for_user(request.user)


@teacher_required
def approval_pending_view(request):
    """Display approval status to teachers awaiting (or rejected from) admin approval."""
    if request.user.is_approved_teacher:
        return redirect("accounts:teacher_dashboard")

    return render(
        request,
        "accounts/approval_pending.html",
        {
            "is_rejected": request.user.is_rejected_teacher,
        },
    )


@student_required
def student_dashboard(request):
    """Render the responsive Student Dashboard with real AcademicRecord and ML estimate data."""
    user = request.user
    records_qs = AcademicRecord.objects.filter(student=user).select_related("teacher")
    latest_record = records_qs.first()
    prediction = predict_for_record(latest_record) if latest_record else None

    # Compute chart percentages on the 0–20 UCI grade scale for accessible bars & summary
    chart_bars = []
    if latest_record:
        if latest_record.first_period_grade is not None:
            g1 = float(latest_record.first_period_grade)
            chart_bars.append({"label": "Period 1 (G1)", "value": round(g1, 1), "pct": round((g1 / 20.0) * 100, 1), "color": "#1E3A5F"})
        if latest_record.second_period_grade is not None:
            g2 = float(latest_record.second_period_grade)
            chart_bars.append({"label": "Period 2 (G2)", "value": round(g2, 1), "pct": round((g2 / 20.0) * 100, 1), "color": "#2563EB"})
        if prediction and prediction.get("grade", {}).get("available"):
            g3_est = float(prediction["grade"]["predicted_grade"])
            chart_bars.append({"label": "Est. Final (G3)", "value": round(g3_est, 1), "pct": round((g3_est / 20.0) * 100, 1), "color": "#0F766E"})

    # Chronological timeline (oldest -> newest, max 12 records) for interactive Chart.js progress graph
    timeline = list(records_qs.order_by("updated_at", "created_at")[:12])
    timeline_labels = []
    g1_series = []
    g2_series = []
    g3_est_series = []
    attendance_series = []
    assignment_series = []

    raw_dates = [rec.updated_at.strftime("%b %d") for rec in timeline]
    has_dup_dates = len(raw_dates) != len(set(raw_dates))

    for idx, rec in enumerate(timeline):
        lbl = raw_dates[idx] if not has_dup_dates else f"{raw_dates[idx]} (#{idx + 1})"
        timeline_labels.append(lbl)
        g1_series.append(round(float(rec.first_period_grade), 2) if rec.first_period_grade is not None else None)
        g2_series.append(round(float(rec.second_period_grade), 2) if rec.second_period_grade is not None else None)
        rec_pred = prediction if (latest_record and rec.pk == latest_record.pk) else predict_for_record(rec)
        g3_val = (
            round(float(rec_pred["grade"]["predicted_grade"]), 2)
            if rec_pred and rec_pred.get("grade", {}).get("available")
            else None
        )
        g3_est_series.append(g3_val)
        attendance_series.append(round(float(rec.attendance_percentage), 2))
        assignment_series.append(round(float(rec.assignment_score), 2))

    performance_chart_data = {
        "hasRecords": bool(timeline),
        "recordCount": len(timeline),
        "timelineLabels": timeline_labels,
        "g1Series": g1_series,
        "g2Series": g2_series,
        "g3EstSeries": g3_est_series,
        "attendanceSeries": attendance_series,
        "assignmentSeries": assignment_series,
        "latestGradePoints": [
            {"label": b["label"], "value": b["value"]} for b in chart_bars
        ],
    }

    context = {
        "active_nav": "dashboard",
        "latest_record": latest_record,
        "prediction": prediction,
        "records_count": records_qs.count(),
        "recent_records": list(records_qs[:5]),
        "chart_bars": chart_bars,
        "performance_chart_data": performance_chart_data,
        "total_quizzes": 0,
        "average_score": 0,
        "attendance_display": (
            f"{latest_record.attendance_percentage}%" if latest_record else "Not available yet"
        ),
        "future_actions": [
            {
                "title": "Practice Quizzes",
                "description": "Attempt saved classroom quizzes and track scores.",
                "icon": "quiz",
                "url_name": "",
            },
            {
                "title": "AI Study Assistant",
                "description": "Notes, MCQs, Explainer, Summarizer & Educational Chat.",
                "icon": "spark",
                "url_name": "genai:hub",
            },
            {
                "title": "Deep Learning Insights",
                "description": "Upcoming neural models for long-term academic patterns.",
                "icon": "chart",
                "url_name": "",
            },
            {
                "title": "Agentic Study Planner",
                "description": (
                    f"Active plan: {active_plan.completion_percentage}% complete."
                    if (active_plan := StudyPlan.objects.filter(student=user, is_active=True).first())
                    else "6-tool autonomous study roadmap & task tracker."
                ),
                "icon": "calendar",
                "url_name": "study_agent:hub",
            },
        ],
    }
    return render(request, "accounts/student_dashboard.html", context)


@approved_teacher_required
def teacher_dashboard(request):
    """Render the responsive Teacher Dashboard with real DB records and ML risk overview."""
    user = request.user
    total_students = User.objects.filter(
        role=User.Role.STUDENT,
        is_staff=False,
        is_superuser=False,
    ).count()
    managed_records = list(
        AcademicRecord.objects.filter(teacher=user).select_related("student")
    )

    # Deduplicate latest record per assigned student (ordered by -updated_at, -created_at)
    latest_by_student = {}
    for rec in managed_records:
        if rec.student_id not in latest_by_student:
            latest_by_student[rec.student_id] = rec

    assigned_students_count = len(latest_by_student)
    at_risk_students = []
    category_counts = {"Low": 0, "Developing": 0, "Good": 0, "Excellent": 0}
    predicted_count = 0

    for rec in latest_by_student.values():
        pred = predict_for_record(rec)
        if pred.get("risk", {}).get("available") and pred["risk"]["is_at_risk"]:
            at_risk_students.append({"record": rec, "prediction": pred})
        if pred.get("grade", {}).get("available"):
            cat_label = pred["grade"]["category"]["label"]
            if cat_label in category_counts:
                category_counts[cat_label] += 1
                predicted_count += 1

    category_overview = [
        {
            "label": name,
            "count": count,
            "pct": round((count / predicted_count) * 100, 1) if predicted_count else 0,
            "range": {"Low": "0–9", "Developing": "10–13", "Good": "14–16", "Excellent": "17–20"}[name],
            "bar_class": {
                "Low": "bg-red-500",
                "Developing": "bg-amber-500",
                "Good": "bg-brand-600",
                "Excellent": "bg-emerald-600",
            }[name],
        }
        for name, count in category_counts.items()
    ]

    recent_records = [
        {"record": rec, "prediction": predict_for_record(rec)}
        for rec in managed_records[:6]
    ]

    context = {
        "active_nav": "dashboard",
        "total_students": total_students,
        "assigned_students_count": assigned_students_count,
        "records_count": len(managed_records),
        "at_risk_count": len(at_risk_students),
        "at_risk_students": at_risk_students[:5],
        "predicted_count": predicted_count,
        "category_overview": category_overview,
        "recent_records": recent_records,
        "total_quizzes": 0,
        "future_actions": [
            {
                "title": "Create Quiz",
                "description": "Build and publish structured assessments for your classes.",
                "icon": "plus",
            },
            {
                "title": "Deep Learning Forecasting",
                "description": "Sequence modeling across semester-wide progress.",
                "icon": "trend",
            },
            {
                "title": "Generative AI Feedback",
                "description": "Draft tailored explanations and study guidance.",
                "icon": "users",
            },
            {
                "title": "Agentic Teaching Assistant",
                "description": "Automated early-intervention workflow coordination.",
                "icon": "chart",
            },
        ],
    }
    return render(request, "accounts/teacher_dashboard.html", context)


@login_required(login_url="accounts:login")
def profile_view(request):
    """Allow authenticated users to view and safely update allowed profile fields."""
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated successfully.")
            return redirect("accounts:profile")
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "active_nav": "profile",
        },
    )


def forgot_password_view(request):
    """
    Allow users to set a new password directly using username or email during
    local development before Gmail SMTP link delivery is configured.
    """
    if request.user.is_authenticated:
        return _redirect_for_user(request.user)

    if request.method == "POST":
        form = DirectPasswordResetForm(request.POST)
        if form.is_valid():
            target_user = form.matched_user
            target_user.set_password(form.cleaned_data["new_password1"])
            target_user.save(update_fields=["password"])
            messages.success(
                request,
                "Your password has been updated. You can now sign in with your new password.",
            )
            return redirect("accounts:login")
    else:
        form = DirectPasswordResetForm()

    return render(request, "accounts/password_reset_form.html", {"form": form})


@admin_required
def admin_dashboard(request):
    """Render the custom dark Admin Overview with real platform metrics and teacher approvals."""
    real_students_qs = User.objects.filter(
        role=User.Role.STUDENT,
        is_staff=False,
        is_superuser=False,
    )
    teachers_qs = User.objects.filter(role=User.Role.TEACHER)
    pending_teachers = list(
        teachers_qs.filter(
            teacher_approval_status=User.ApprovalStatus.PENDING
        ).order_by("-created_at")
    )
    recent_users = list(User.objects.order_by("-created_at")[:8])

    context = {
        "active_nav": "dashboard",
        "total_users": User.objects.count(),
        "total_students": real_students_qs.count(),
        "approved_teachers_count": teachers_qs.filter(
            teacher_approval_status=User.ApprovalStatus.APPROVED
        ).count(),
        "pending_teachers_count": len(pending_teachers),
        "pending_teachers": pending_teachers,
        "total_records": AcademicRecord.objects.count(),
        "total_handwriting": HandwritingSubmission.objects.count(),
        "total_genai": GeneratedContent.objects.count(),
        "total_plans": StudyPlan.objects.count(),
        "recent_users": recent_users,
    }
    return render(request, "accounts/admin_dashboard.html", context)


@require_POST
@admin_required
def admin_teacher_decision(request, pk):
    """Allow an administrator to approve or reject a teacher account directly."""
    target = get_object_or_404(User, pk=pk, role=User.Role.TEACHER)
    decision = (request.POST.get("decision") or "").strip().upper()
    if decision == "APPROVE":
        target.teacher_approval_status = User.ApprovalStatus.APPROVED
        target.save(update_fields=["teacher_approval_status"])
        messages.success(request, f"Approved teacher account for {target.display_name}.")
    elif decision == "REJECT":
        target.teacher_approval_status = User.ApprovalStatus.REJECTED
        target.save(update_fields=["teacher_approval_status"])
        messages.info(request, f"Marked teacher account for {target.display_name} as rejected.")
    else:
        messages.error(request, "Invalid moderation action requested.")
    return redirect("accounts:admin_dashboard")
