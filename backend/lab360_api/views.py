"""Read-only Django REST Framework views for the Lab360 Explorer API."""

from __future__ import annotations

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from .repository import repository


@api_view(["GET"])
def health_check(request: Request) -> Response:  # noqa: ARG001
    families = repository.list_families()
    products = repository.list_products()
    offerings_count = sum(len(family["offerings"]) for family in families)
    return Response(
        {
            "status": "ok",
            "service": "lab360-api-django",
            "version": settings.LAB360_API_VERSION,
            "familiesCount": len(families),
            "offeringsCount": offerings_count,
            "productsCount": len(products),
        }
    )


@api_view(["GET"])
def get_meta(request: Request) -> Response:  # noqa: ARG001
    """Return data provenance and pending verification items."""
    return Response({"success": True, "data": repository.get_meta()})


@api_view(["GET"])
def get_families(request: Request) -> Response:  # noqa: ARG001
    """Return all Lab360 families and their associated offerings."""
    return Response({"success": True, "data": repository.list_families()})


@api_view(["GET"])
def get_family(request: Request, family_id: str) -> Response:  # noqa: ARG001
    """Return a single Lab360 family by its stable ID."""
    family = repository.get_family(family_id)
    if family is None:
        return Response(
            {"success": False, "message": f"Family '{family_id}' not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    return Response({"success": True, "data": family})


@api_view(["GET"])
def get_products(request: Request) -> Response:
    """Return Lab360 ecosystem products derived from the single source of truth."""
    group = request.query_params.get("group")
    return Response({"success": True, "data": repository.list_products(group=group)})


@api_view(["GET"])
def get_product(request: Request, product_id: str) -> Response:  # noqa: ARG001
    """Return a single Lab360 ecosystem product by its stable ID."""
    product = repository.get_product(product_id)
    if product is None:
        return Response(
            {"success": False, "message": f"Product '{product_id}' not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    return Response({"success": True, "data": product})
