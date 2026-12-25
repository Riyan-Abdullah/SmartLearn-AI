"""URL routes for the handwriting app."""

from django.urls import path
from . import views

app_name = "handwriting"

urlpatterns = [
    path("handwriting/", views.student_handwriting_list, name="list"),
    path("handwriting/upload/", views.handwriting_upload, name="upload"),
    path("handwriting/manage/", views.teacher_handwriting_list, name="teacher_list"),
    path("handwriting/<int:pk>/", views.submission_detail, name="detail"),
]
