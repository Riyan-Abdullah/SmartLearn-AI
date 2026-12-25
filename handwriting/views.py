"""
Views for student handwriting uploads and approved-teacher submission review.

Security enforced on the server side:
- Students can upload images and view ONLY their own submissions.
- Approved teachers can view submissions ONLY for students who have an
  AcademicRecord assigned to that teacher.
- Unapproved teachers are redirected to approval_pending.
- Cross-role and unauthorized access returns HTTP 403.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from academics.models import AcademicRecord
from accounts.decorators import approved_teacher_required, student_required
from .forms import HandwritingUploadForm
from .models import HandwritingSubmission
from .services.recognition_service import get_model_status, process_submission


@student_required
def student_handwriting_list(request):
    """Show the authenticated student's handwriting submissions and model availability."""
    submissions = HandwritingSubmission.objects.filter(student=request.user)
    return render(
        request,
        "handwriting/student_list.html",
        {
            "active_nav": "handwriting",
            "submissions": submissions,
            "model_status": get_model_status(),
        },
    )


@student_required
def handwriting_upload(request):
    """Handle student handwritten word image uploads and run inference if model is ready."""
    model_status = get_model_status()

    if request.method == "POST":
        form = HandwritingUploadForm(request.POST, request.FILES)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.student = request.user
            submission.processing_status = HandwritingSubmission.Status.PENDING
            submission.full_clean()
            submission.save()

            process_submission(submission)

            if submission.processing_status == HandwritingSubmission.Status.COMPLETED:
                messages.success(request, "Your handwriting image was processed successfully.")
            else:
                messages.warning(request, submission.error_message)
            return redirect("handwriting:detail", pk=submission.pk)
    else:
        form = HandwritingUploadForm()

    return render(
        request,
        "handwriting/upload.html",
        {
            "active_nav": "handwriting",
            "form": form,
            "model_status": model_status,
        },
    )


@approved_teacher_required
def teacher_handwriting_list(request):
    """List submissions exclusively for students assigned to this approved teacher."""
    authorized_student_ids = AcademicRecord.objects.filter(
        teacher=request.user
    ).values_list("student_id", flat=True).distinct()

    submissions = HandwritingSubmission.objects.filter(
        student_id__in=authorized_student_ids
    ).select_related("student")

    return render(
        request,
        "handwriting/teacher_list.html",
        {
            "active_nav": "handwriting",
            "submissions": submissions,
            "model_status": get_model_status(),
        },
    )


@login_required(login_url="accounts:login")
def submission_detail(request, pk):
    """
    Display a single handwriting submission with strict ownership / teacher authorization.
    """
    submission = get_object_or_404(
        HandwritingSubmission.objects.select_related("student"),
        pk=pk,
    )
    user = request.user

    if user.is_student:
        if submission.student_id != user.pk:
            raise PermissionDenied("You can only view your own handwriting submissions.")
    elif user.is_teacher:
        if not user.is_approved_teacher:
            return redirect("accounts:approval_pending")
        is_authorized = AcademicRecord.objects.filter(
            teacher=user, student_id=submission.student_id
        ).exists()
        if not is_authorized:
            raise PermissionDenied("You are not authorized to view this student's submission.")
    else:
        raise PermissionDenied("You do not have permission to view this submission.")

    return render(
        request,
        "handwriting/detail.html",
        {
            "active_nav": "handwriting",
            "submission": submission,
            "model_status": get_model_status(),
        },
    )
