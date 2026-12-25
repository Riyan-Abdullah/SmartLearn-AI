"""Django Admin registration for HandwritingSubmission."""

from django.contrib import admin
from .models import HandwritingSubmission


@admin.register(HandwritingSubmission)
class HandwritingSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "processing_status",
        "recognized_text",
        "model_version",
        "created_at",
        "processed_at",
    )
    list_filter = ("processing_status", "created_at")
    search_fields = ("student__username", "student__email", "recognized_text")
    readonly_fields = ("created_at", "processed_at")
