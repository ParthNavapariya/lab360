from django.urls import path

from . import views

urlpatterns = [
    path("api/lab360/families", views.get_families, name="lab360-families"),
    path("api/lab360/products", views.get_products, name="lab360-products"),
]
