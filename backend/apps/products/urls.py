"""
URL routes for products app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers

from .views import ProductViewSet, ProductSizeViewSet, PublicProductView

router = DefaultRouter()
router.register(r'', ProductViewSet, basename='product')

# Nested router for product sizes
products_router = routers.NestedDefaultRouter(router, r'', lookup='product')
products_router.register(r'sizes', ProductSizeViewSet, basename='product-sizes')

urlpatterns = [
    path('public/<uuid:id>/', PublicProductView.as_view(), name='public-product'),
    path('', include(router.urls)),
    path('', include(products_router.urls)),
]
