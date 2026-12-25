"""
Django Admin configuration for SmartLearn AI custom users.

Enables authorized administrators to inspect, filter, search, approve/reject
teacher accounts, and activate/deactivate accounts safely.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """Admin interface for managing Student and Teacher accounts."""

    list_display = (
        "username",
        "email",
        "full_name_display",
        "role",
        "teacher_approval_status",
        "is_active",
        "is_staff",
        "created_at",
    )
    list_filter = (
        "role",
        "teacher_approval_status",
        "is_active",
        "is_staff",
        "created_at",
    )
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "last_login", "date_joined")

    fieldsets = UserAdmin.fieldsets + (
        (
            "SmartLearn AI Profile",
            {
                "fields": (
                    "role",
                    "teacher_approval_status",
                    "phone_number",
                    "profile_image",
                    "created_at",
                ),
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "SmartLearn AI Profile",
            {
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "role",
                    "teacher_approval_status",
                    "phone_number",
                ),
            },
        ),
    )

    actions = (
        "approve_selected_teachers",
        "reject_selected_teachers",
        "activate_selected_users",
        "deactivate_selected_users",
    )

    @admin.display(description="Full Name")
    def full_name_display(self, obj):
        return obj.get_full_name() or "—"

    @admin.action(description="Approve selected teacher accounts")
    def approve_selected_teachers(self, request, queryset):
        updated = queryset.filter(role=CustomUser.Role.TEACHER).update(
            teacher_approval_status=CustomUser.ApprovalStatus.APPROVED,
            is_active=True,
        )
        self.message_user(request, f"Approved {updated} teacher account(s).")

    @admin.action(description="Reject selected teacher accounts")
    def reject_selected_teachers(self, request, queryset):
        updated = queryset.filter(role=CustomUser.Role.TEACHER).update(
            teacher_approval_status=CustomUser.ApprovalStatus.REJECTED
        )
        self.message_user(request, f"Marked {updated} teacher account(s) as rejected.")

    @admin.action(description="Activate selected user accounts")
    def activate_selected_users(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"Activated {updated} account(s).")

    @admin.action(description="Deactivate selected user accounts")
    def deactivate_selected_users(self, request, queryset):
        # Prevent admins from accidentally locking themselves out
        safe_qs = queryset.exclude(pk=request.user.pk)
        updated = safe_qs.update(is_active=False)
        self.message_user(request, f"Deactivated {updated} account(s).")
