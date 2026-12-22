"""Consistent JSON error envelope for Django REST Framework exceptions."""

from __future__ import annotations

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("lab360_api")


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail:
            message = str(detail["detail"])
        elif isinstance(detail, dict) and "message" in detail:
            message = str(detail["message"])
        else:
            message = "Request failed."
        response.data = {"success": False, "message": message}
        return response

    logger.exception("Unhandled error in Lab360 Django API", exc_info=exc)
    return Response(
        {
            "success": False,
            "message": "Internal server error while loading Lab360 data.",
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
