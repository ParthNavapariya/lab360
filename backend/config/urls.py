"""Root URL configuration for the Lab360 Django API."""

from django.http import JsonResponse
from django.urls import include, path


def handler404(request, exception=None):  # noqa: ARG001
    return JsonResponse(
        {"success": False, "message": "Endpoint not found."},
        status=404,
    )


def handler500(request):  # noqa: ARG001
    return JsonResponse(
        {
            "success": False,
            "message": "Internal server error while loading Lab360 data.",
        },
        status=500,
    )


urlpatterns = [
    path("", include("lab360_api.urls")),
]
