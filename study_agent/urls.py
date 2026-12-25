"""URL routes for the study_agent application."""

from django.urls import path
from . import views

app_name = "study_agent"

urlpatterns = [
    path("agent/", views.agent_hub, name="hub"),
    path("agent/sessions/<int:pk>/", views.session_detail, name="session_detail"),
    path("agent/plans/<int:pk>/", views.plan_detail, name="plan_detail"),
    path("agent/plans/<int:pk>/delete/", views.plan_delete, name="plan_delete"),
    path(
        "agent/plans/<int:plan_id>/tasks/<int:task_id>/status/",
        views.task_update_status,
        name="task_status",
    ),
]
