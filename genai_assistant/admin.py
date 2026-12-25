"""Django Admin registration for Generative AI models."""

from django.contrib import admin
from .models import ChatMessage, ChatSession, GeneratedContent


@admin.register(GeneratedContent)
class GeneratedContentAdmin(admin.ModelAdmin):
    list_display = ("title", "feature_type", "language", "user", "provider_name", "model_name", "created_at")
    list_filter = ("feature_type", "language", "difficulty", "provider_name", "created_at")
    search_fields = ("title", "user__username", "user__email")
    readonly_fields = ("created_at",)


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("role", "content", "created_at")


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "language", "updated_at")
    list_filter = ("language", "updated_at")
    search_fields = ("title", "user__username", "user__email")
    inlines = [ChatMessageInline]
