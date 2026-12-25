"""URL routes for the genai_assistant application."""

from django.urls import path
from . import views

app_name = "genai"

urlpatterns = [
    path("ai/", views.ai_hub, name="hub"),
    path("ai/notes/", views.notes_view, name="notes"),
    path("ai/mcqs/", views.mcqs_view, name="mcqs"),
    path("ai/explainer/", views.explainer_view, name="explainer"),
    path("ai/summarizer/", views.summarizer_view, name="summarizer"),
    path("ai/chat/", views.chat_home, name="chat"),
    path("ai/chat/<int:pk>/", views.chat_session_view, name="chat_session"),
    path("ai/chat/<int:pk>/delete/", views.chat_delete, name="chat_delete"),
    path("ai/history/", views.history_list, name="history"),
    path("ai/history/<int:pk>/", views.history_detail, name="detail"),
    path("ai/history/<int:pk>/delete/", views.history_delete, name="delete"),
]
