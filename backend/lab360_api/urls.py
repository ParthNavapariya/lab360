"""URL routes for the Lab360 API (optional trailing slashes to avoid redirects)."""

from django.urls import re_path

from . import views

urlpatterns = [
    re_path(r"^health/?$", views.health_check, name="lab360-health"),
    re_path(r"^api/lab360/meta/?$", views.get_meta, name="lab360-meta"),
    re_path(r"^api/lab360/families/?$", views.get_families, name="lab360-families"),
    re_path(
        r"^api/lab360/families/(?P<family_id>[^/]+)/?$",
        views.get_family,
        name="lab360-family-detail",
    ),
    re_path(r"^api/lab360/products/?$", views.get_products, name="lab360-products"),
    re_path(
        r"^api/lab360/products/(?P<product_id>[^/]+)/?$",
        views.get_product,
        name="lab360-product-detail",
    ),
]
