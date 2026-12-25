"""
URL configuration for the core application.

Defines public platform routes:
- Home landing page (/)
Authentication, profile, and role dashboards live in the accounts app.
"""

from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
]
