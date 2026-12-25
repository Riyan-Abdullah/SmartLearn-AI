"""Django Admin registration for AcademicRecord."""

from django.contrib import admin
from .models import AcademicRecord


@admin.register(AcademicRecord)
class AcademicRecordAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "teacher",
        "study_time_category",
        "attendance_percentage",
        "assignment_score",
        "absences",
        "past_failures",
        "first_period_grade",
        "second_period_grade",
        "updated_at",
    )
    list_filter = ("study_time_category", "past_failures", "updated_at")
    search_fields = (
        "student__username",
        "student__email",
        "student__first_name",
        "student__last_name",
        "teacher__username",
    )
    readonly_fields = ("created_at", "updated_at")
