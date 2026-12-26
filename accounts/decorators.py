"""
Role-based access control decorators and mixins for SmartLearn AI.

Enforces server-side authorization on every protected dashboard and profile route:
- Anonymous users are redirected to the login page.
- Students cannot access teacher pages (HTTP 403).
- Teachers cannot access student-only pages (HTTP 403).
- Unapproved teachers are redirected to the approval-pending page.
"""

from functools import wraps
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def student_required(view_func):
    """Allow access only to authenticated STUDENT accounts."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if request.user.is_superuser or request.user.is_staff:
            return redirect("accounts:admin_dashboard")
        if not request.user.is_student:
            raise PermissionDenied("This page is restricted to student accounts.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def admin_required(view_func):
    """Allow access only to authenticated staff/superuser administrators."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not (request.user.is_superuser or request.user.is_staff):
            raise PermissionDenied("This page is restricted to platform administrators.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def teacher_required(view_func):
    """Allow access only to authenticated TEACHER accounts (regardless of approval status)."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_teacher:
            raise PermissionDenied("This page is restricted to teacher accounts.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def approved_teacher_required(view_func):
    """Allow access only to authenticated TEACHER accounts approved by an admin."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_teacher:
            raise PermissionDenied("This page is restricted to teacher accounts.")
        if not request.user.is_approved_teacher:
            return redirect("accounts:approval_pending")
        return view_func(request, *args, **kwargs)

    return _wrapped


class StudentRequiredMixin(LoginRequiredMixin):
    """Class-based view mixin restricting access to authenticated students."""

    login_url = "accounts:login"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_student:
            raise PermissionDenied("This page is restricted to student accounts.")
        return super().dispatch(request, *args, **kwargs)


class TeacherRequiredMixin(LoginRequiredMixin):
    """Class-based view mixin restricting access to authenticated teachers."""

    login_url = "accounts:login"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_teacher:
            raise PermissionDenied("This page is restricted to teacher accounts.")
        return super().dispatch(request, *args, **kwargs)


class ApprovedTeacherRequiredMixin(TeacherRequiredMixin):
    """Class-based view mixin restricting access to approved teachers only."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_teacher:
            raise PermissionDenied("This page is restricted to teacher accounts.")
        if not request.user.is_approved_teacher:
            return redirect("accounts:approval_pending")
        return super().dispatch(request, *args, **kwargs)
