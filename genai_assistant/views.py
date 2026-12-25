"""
Views for SmartLearn AI Phase 5 (Generative AI) features.

RBAC policy:
- Anonymous users -> redirected to login.
- Unapproved teachers -> redirected to /approval-pending/.
- Students and Approved Teachers -> allowed access to all 5 tools.
- Every saved GeneratedContent / ChatSession is strictly owner-only (HTTP 403 otherwise).
"""

from functools import wraps
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    ChatMessageForm,
    ChatSessionForm,
    MCQGeneratorForm,
    NotesGeneratorForm,
    SummarizerForm,
    TopicExplainerForm,
)
from .models import ChatSession, GeneratedContent
from .services.ai_service import (
    explain_topic,
    generate_mcqs,
    generate_notes,
    send_chat_message,
    summarize_material,
)
from .services.base_provider import AIProviderError
from .services.factory import get_provider_status


def ai_user_required(view_func):
    """Allow Students and Approved Teachers; redirect unapproved teachers and anonymous users."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if request.user.is_teacher and not request.user.is_approved_teacher:
            return redirect("accounts:approval_pending")
        if not (request.user.is_student or request.user.is_approved_teacher):
            raise PermissionDenied("Your account does not have access to AI study tools.")
        return view_func(request, *args, **kwargs)

    return _wrapped


@ai_user_required
def ai_hub(request):
    """Central hub linking to all 5 Generative AI tools and recent saved outputs."""
    recent_items = GeneratedContent.objects.filter(user=request.user)[:6]
    recent_chats = ChatSession.objects.filter(user=request.user)[:4]
    return render(
        request,
        "genai_assistant/hub.html",
        {
            "active_nav": "genai",
            "provider_status": get_provider_status(),
            "recent_items": recent_items,
            "recent_chats": recent_chats,
        },
    )


@ai_user_required
def notes_view(request):
    generated = None
    error_message = ""
    if request.method == "POST":
        form = NotesGeneratorForm(request.POST)
        if form.is_valid():
            try:
                generated = generate_notes(
                    user=request.user,
                    topic=form.cleaned_data["topic"],
                    level=form.cleaned_data["level"],
                    language=form.cleaned_data["language"],
                    extra_focus=form.cleaned_data["extra_focus"],
                )
                messages.success(request, "Structured notes generated and saved to your history.")
            except AIProviderError as exc:
                error_message = exc.user_message
    else:
        form = NotesGeneratorForm()

    return render(
        request,
        "genai_assistant/notes.html",
        {
            "active_nav": "genai",
            "form": form,
            "generated": generated,
            "error_message": error_message,
            "provider_status": get_provider_status(),
        },
    )


@ai_user_required
def mcqs_view(request):
    generated = None
    error_message = ""
    if request.method == "POST":
        form = MCQGeneratorForm(request.POST)
        if form.is_valid():
            try:
                generated = generate_mcqs(
                    user=request.user,
                    topic=form.cleaned_data["topic"],
                    count=form.cleaned_data["question_count"],
                    difficulty=form.cleaned_data["difficulty"],
                    language=form.cleaned_data["language"],
                )
                messages.success(request, "MCQs generated and saved to your history.")
            except AIProviderError as exc:
                error_message = exc.user_message
    else:
        form = MCQGeneratorForm()

    return render(
        request,
        "genai_assistant/mcqs.html",
        {
            "active_nav": "genai",
            "form": form,
            "generated": generated,
            "error_message": error_message,
            "provider_status": get_provider_status(),
        },
    )


@ai_user_required
def explainer_view(request):
    generated = None
    error_message = ""
    if request.method == "POST":
        form = TopicExplainerForm(request.POST)
        if form.is_valid():
            try:
                generated = explain_topic(
                    user=request.user,
                    topic=form.cleaned_data["topic"],
                    level=form.cleaned_data["level"],
                    language=form.cleaned_data["language"],
                    question=form.cleaned_data["specific_question"],
                )
                messages.success(request, "Topic explanation generated and saved.")
            except AIProviderError as exc:
                error_message = exc.user_message
    else:
        form = TopicExplainerForm()

    return render(
        request,
        "genai_assistant/explainer.html",
        {
            "active_nav": "genai",
            "form": form,
            "generated": generated,
            "error_message": error_message,
            "provider_status": get_provider_status(),
        },
    )


@ai_user_required
def summarizer_view(request):
    generated = None
    error_message = ""
    if request.method == "POST":
        form = SummarizerForm(request.POST)
        if form.is_valid():
            try:
                generated = summarize_material(
                    user=request.user,
                    title=form.cleaned_data["title"],
                    source_text=form.cleaned_data["source_text"],
                    style=form.cleaned_data["style"],
                    language=form.cleaned_data["language"],
                )
                messages.success(request, "Summary generated and saved to your history.")
            except AIProviderError as exc:
                error_message = exc.user_message
    else:
        form = SummarizerForm()

    return render(
        request,
        "genai_assistant/summarizer.html",
        {
            "active_nav": "genai",
            "form": form,
            "generated": generated,
            "error_message": error_message,
            "provider_status": get_provider_status(),
        },
    )


@ai_user_required
def chat_home(request):
    """Show the user's chat sessions and allow creating a new conversation."""
    sessions = ChatSession.objects.filter(user=request.user)
    if request.method == "POST":
        form = ChatSessionForm(request.POST)
        if form.is_valid():
            session = ChatSession.objects.create(
                user=request.user,
                language=form.cleaned_data["language"],
            )
            return redirect("genai:chat_session", pk=session.pk)
    else:
        form = ChatSessionForm()

    return render(
        request,
        "genai_assistant/chat.html",
        {
            "active_nav": "genai",
            "sessions": sessions,
            "active_session": None,
            "chat_messages": [],
            "session_form": form,
            "message_form": ChatMessageForm(),
            "error_message": "",
            "provider_status": get_provider_status(),
        },
    )


@ai_user_required
def chat_session_view(request, pk):
    """Active multi-turn educational chat conversation (strict owner-only)."""
    session = get_object_or_404(ChatSession, pk=pk)
    if session.user_id != request.user.pk:
        raise PermissionDenied("You can only access your own AI chat sessions.")

    sessions = ChatSession.objects.filter(user=request.user)
    error_message = ""

    if request.method == "POST":
        message_form = ChatMessageForm(request.POST)
        if message_form.is_valid():
            try:
                send_chat_message(session=session, user_message=message_form.cleaned_data["message"])
                return redirect("genai:chat_session", pk=session.pk)
            except AIProviderError as exc:
                error_message = exc.user_message
    else:
        message_form = ChatMessageForm()

    return render(
        request,
        "genai_assistant/chat.html",
        {
            "active_nav": "genai",
            "sessions": sessions,
            "active_session": session,
            "chat_messages": session.messages.all(),
            "session_form": ChatSessionForm(initial={"language": session.language}),
            "message_form": message_form,
            "error_message": error_message,
            "provider_status": get_provider_status(),
        },
    )


@ai_user_required
@require_POST
def chat_delete(request, pk):
    session = get_object_or_404(ChatSession, pk=pk)
    if session.user_id != request.user.pk:
        raise PermissionDenied("You can only delete your own chat sessions.")
    session.delete()
    messages.success(request, "Chat session deleted.")
    return redirect("genai:chat")


@ai_user_required
def history_list(request):
    items = GeneratedContent.objects.filter(user=request.user)
    feature_filter = request.GET.get("type", "").strip().upper()
    valid_types = {choice[0] for choice in GeneratedContent.FeatureType.choices}
    if feature_filter in valid_types:
        items = items.filter(feature_type=feature_filter)
    else:
        feature_filter = ""

    return render(
        request,
        "genai_assistant/history.html",
        {
            "active_nav": "genai",
            "items": items,
            "feature_filter": feature_filter,
            "feature_choices": GeneratedContent.FeatureType.choices,
        },
    )


@ai_user_required
def history_detail(request, pk):
    item = get_object_or_404(GeneratedContent, pk=pk)
    if item.user_id != request.user.pk:
        raise PermissionDenied("You can only view your own saved AI content.")
    return render(
        request,
        "genai_assistant/detail.html",
        {
            "active_nav": "genai",
            "item": item,
        },
    )


@ai_user_required
@require_POST
def history_delete(request, pk):
    item = get_object_or_404(GeneratedContent, pk=pk)
    if item.user_id != request.user.pk:
        raise PermissionDenied("You can only delete your own saved AI content.")
    item.delete()
    messages.success(request, "Saved item deleted.")
    return redirect("genai:history")
