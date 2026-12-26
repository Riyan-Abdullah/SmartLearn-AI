"""
Views for AcademicRecord management with strict role-based authorization.

- Approved teachers can create, list, view, and update records they manage.
- Students can view ONLY their own academic records (never other students' records).
- Unapproved teachers are redirected to approval_pending.
- Cross-role or cross-user unauthorized access raises HTTP 403.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import approved_teacher_required, student_required
from .forms import AcademicRecordForm
from .models import AcademicRecord
from .services.ml_service import predict_for_record


@student_required
def student_records_list(request):
    """Display the authenticated student's own academic records and ML estimates."""
    records = AcademicRecord.objects.filter(student=request.user).select_related("teacher")
    enriched = [
        {"record": rec, "prediction": predict_for_record(rec)}
        for rec in records
    ]
    return render(
        request,
        "academics/student_records.html",
        {
            "active_nav": "records",
            "enriched_records": enriched,
        },
    )


@approved_teacher_required
def teacher_records_list(request):
    """Display academic records managed by the authenticated approved teacher."""
    records = AcademicRecord.objects.filter(teacher=request.user).select_related("student")
    enriched = [
        {"record": rec, "prediction": predict_for_record(rec)}
        for rec in records
    ]
    return render(
        request,
        "academics/teacher_records.html",
        {
            "active_nav": "records",
            "enriched_records": enriched,
        },
    )


@approved_teacher_required
def record_create(request):
    """Allow an approved teacher to create a new AcademicRecord."""
    if request.method == "POST":
        form = AcademicRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.teacher = request.user
            record.full_clean()
            record.save()
            messages.success(
                request,
                f"Academic record saved for {record.student.display_name}.",
            )
            return redirect("academics:record_detail", pk=record.pk)
    else:
        form = AcademicRecordForm()

    return render(
        request,
        "academics/record_form.html",
        {
            "active_nav": "records",
            "form": form,
            "is_edit": False,
        },
    )


@approved_teacher_required
def record_edit(request, pk):
    """Allow only the managing approved teacher to edit an AcademicRecord."""
    record = get_object_or_404(AcademicRecord.objects.select_related("student"), pk=pk)
    if record.teacher_id != request.user.pk:
        raise PermissionDenied("You are not authorized to edit this academic record.")

    if request.method == "POST":
        form = AcademicRecordForm(request.POST, instance=record)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.teacher = request.user
            updated.full_clean()
            updated.save()
            messages.success(
                request,
                f"Academic record updated for {updated.student.display_name}.",
            )
            return redirect("academics:record_detail", pk=updated.pk)
    else:
        form = AcademicRecordForm(instance=record)

    return render(
        request,
        "academics/record_form.html",
        {
            "active_nav": "records",
            "form": form,
            "record": record,
            "is_edit": True,
        },
    )


@login_required(login_url="accounts:login")
def record_detail(request, pk):
    """
    Show full academic record details & ML estimates.

    - Students may view only their own records.
    - Approved teachers may view only records assigned to them.
    """
    record = get_object_or_404(
        AcademicRecord.objects.select_related("student", "teacher"),
        pk=pk,
    )
    user = request.user

    if user.is_student:
        if record.student_id != user.pk:
            raise PermissionDenied("You can only view your own academic records.")
    elif user.is_teacher:
        if not user.is_approved_teacher:
            return redirect("accounts:approval_pending")
        if record.teacher_id != user.pk:
            raise PermissionDenied("You are not authorized to view this academic record.")
    else:
        raise PermissionDenied("You do not have permission to view this academic record.")

    prediction = predict_for_record(record)
    return render(
        request,
        "academics/record_detail.html",
        {
            "active_nav": "records",
            "record": record,
            "prediction": prediction,
        },
    )


@require_POST
@approved_teacher_required
def record_delete(request, pk):
    """Allow only the managing approved teacher to delete an AcademicRecord via POST."""
    record = get_object_or_404(AcademicRecord.objects.select_related("student"), pk=pk)
    if record.teacher_id != request.user.pk:
        raise PermissionDenied("You are not authorized to delete this academic record.")

    student_name = record.student.display_name
    record.delete()
    messages.success(request, f"Academic record deleted for {student_name}.")
    return redirect("academics:teacher_records")
