"""
Canonical authorization helpers for SmartLearn AI Phase 6.

Uses the verified teacher-student assignment mechanism from `academics.AcademicRecord`
(identical to Phase 4 `handwriting/views.py`) — never invents fake assignment tables.
"""

from academics.models import AcademicRecord


def is_teacher_authorized_for_student(teacher, student) -> bool:
    """
    Return True ONLY if `teacher` is an approved TEACHER who manages at least
    one `AcademicRecord` belonging to `student`.
    """
    if not (teacher and student):
        return False
    if not getattr(teacher, "is_approved_teacher", False):
        return False
    if not getattr(student, "is_student", False):
        return False
    return AcademicRecord.objects.filter(teacher=teacher, student=student).exists()


def get_authorized_students_for_teacher(teacher):
    """Return queryset of active STUDENT users assigned to an approved teacher."""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    if not getattr(teacher, "is_approved_teacher", False):
        return User.objects.none()

    student_ids = (
        AcademicRecord.objects.filter(teacher=teacher)
        .values_list("student_id", flat=True)
        .distinct()
    )
    return User.objects.filter(
        pk__in=student_ids,
        role="STUDENT",
        is_active=True,
        is_staff=False,
        is_superuser=False,
    ).order_by("first_name", "last_name", "username")


def can_view_student_planning_data(actor, student) -> bool:
    """Allow owning student OR authorized approved teacher."""
    if not actor or not actor.is_authenticated:
        return False
    if actor.is_student:
        return actor.pk == student.pk
    if actor.is_teacher:
        return is_teacher_authorized_for_student(actor, student)
    return False
