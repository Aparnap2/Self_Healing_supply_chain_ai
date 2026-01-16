"""
Main URL Configuration for Supply Chain Backend.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.decorators import api_view
from rest_framework.response import Response

@api_view(["GET"])
def health_check(request):
    """Health check endpoint."""
    return Response({"status": "healthy", "service": "supply-chain-backend"})

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("backend.api.urls")),
    path("health/", health_check, name="health-check"),
]
