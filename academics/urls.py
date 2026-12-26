"""URL configuration for the academics application."""

from django.urls import path
from . import views

app_name = "academics"

urlpatterns = [
    path("records/my/", views.student_records_list, name="student_records"),
    path("records/manage/", views.teacher_records_list, name="teacher_records"),
    path("records/new/", views.record_create, name="record_create"),
    path("records/<int:pk>/", views.record_detail, name="record_detail"),
    path("records/<int:pk>/edit/", views.record_edit, name="record_edit"),
    path("records/<int:pk>/delete/", views.record_delete, name="record_delete"),
]
