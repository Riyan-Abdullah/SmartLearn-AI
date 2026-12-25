"""
Views for SmartLearn AI authentication, role-based dashboards, and profile management.
"""

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from academics.models import AcademicRecord
from academics.services.ml_service import predict_for_record
from study_agent.models import StudyPlan
from .decorators import (
    approved_teacher_required,
    student_required,
    teacher_required,
)
from .forms import LoginForm, ProfileUpdateForm, RegistrationForm

User = get_user_model()

# Remember-me session duration (14 days in seconds)
REMEMBER_ME_EXPIRY_SECONDS = 60 * 60 * 24 * 14


def _redirect_for_user(user):
    """Send an authenticated user to the dashboard appropriate for their role and approval."""
    if user.is_student:
        return redirect("accounts:student_dashboard")
    if user.is_teacher:
        if user.is_approved_teacher:
            return redirect("accounts:teacher_dashboard")
        return redirect("accounts:approval_pending")
    if user.is_staff or user.is_superuser:
        return redirect("admin:index")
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

    # Compute chart percentages on the 0–20 UCI grade scale for accessible SVG bars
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

    context = {
        "active_nav": "dashboard",
        "latest_record": latest_record,
        "prediction": prediction,
        "records_count": records_qs.count(),
        "recent_records": list(records_qs[:5]),
        "chart_bars": chart_bars,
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
    total_students = User.objects.filter(role=User.Role.STUDENT).count()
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
