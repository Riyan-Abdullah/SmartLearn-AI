"""
URL configuration for the accounts application.
"""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("forgot-password/", views.forgot_password_view, name="password_reset"),
    path("approval-pending/", views.approval_pending_view, name="approval_pending"),
    path("dashboard/", views.dashboard_dispatch, name="dashboard"),
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path(
        "dashboard/admin/teachers/<int:pk>/decision/",
        views.admin_teacher_decision,
        name="admin_teacher_decision",
    ),
    path("dashboard/student/", views.student_dashboard, name="student_dashboard"),
    path("dashboard/teacher/", views.teacher_dashboard, name="teacher_dashboard"),
    path("profile/", views.profile_view, name="profile"),
]
