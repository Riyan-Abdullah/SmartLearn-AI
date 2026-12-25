"""Django Admin registration for Phase 6 Agentic AI models."""

from django.contrib import admin
from .models import AgentSession, AgentToolCall, StudyPlan, StudyTask


class AgentToolCallInline(admin.TabularInline):
    model = AgentToolCall
    extra = 0
    readonly_fields = ("step_number", "tool_name", "status", "execution_ms", "error_message", "created_at")


@admin.register(AgentSession)
class AgentSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "initiated_by", "status", "plan_days", "total_steps", "model_name", "created_at")
    list_filter = ("status", "language", "created_at")
    search_fields = ("student__username", "student__email", "goal")
    readonly_fields = ("created_at", "completed_at")
    inlines = [AgentToolCallInline]


class StudyTaskInline(admin.TabularInline):
    model = StudyTask
    extra = 0


@admin.register(StudyPlan)
class StudyPlanAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "duration_days", "is_active", "completion_percentage", "created_at")
    list_filter = ("is_active", "duration_days", "created_at")
    search_fields = ("title", "student__username", "student__email")
    inlines = [StudyTaskInline]
