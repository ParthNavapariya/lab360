from django.http import JsonResponse
from django.urls import include, path


def handler404(request, exception=None):
    return JsonResponse(
        {"success": False, "message": "Endpoint not found."},
        status=404,
    )


def handler500(request):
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
