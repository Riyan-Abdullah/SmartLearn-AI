"""
Views for the SmartLearn AI core application.

Handles public marketing/informational pages such as the home landing page.
"""

from django.shortcuts import render


def home(request):
    """Render the SmartLearn AI public landing page."""
    return render(request, "home.html")
