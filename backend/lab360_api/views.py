from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from .repository import repository


@api_view(["GET"])
def get_families(request: Request) -> Response:
    return Response({"success": True, "data": repository.list_families()})


@api_view(["GET"])
def get_products(request: Request) -> Response:
    return Response({"success": True, "data": repository.list_products()})
