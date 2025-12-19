"""
URL routes for tryon app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    CreateTryOnView,
    GetTryOnView,
    UserTryOnListView,
    MerchantTryOnViewSet
)

router = DefaultRouter()
router.register(r'merchant', MerchantTryOnViewSet, basename='merchant-tryon')

urlpatterns = [
    path('', CreateTryOnView.as_view(), name='create-tryon'),
    path('<uuid:id>/', GetTryOnView.as_view(), name='get-tryon'),
    path('my/', UserTryOnListView.as_view(), name='user-tryons'),
    path('', include(router.urls)),
]
