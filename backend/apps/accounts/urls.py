"""
URL routes for accounts app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    RegisterView,
    MerchantRegisterView,
    UserProfileView,
    MerchantProfileView,
    RegenerateApiKeyView,
    ProfileViewSet
)

router = DefaultRouter()
router.register(r'profiles', ProfileViewSet, basename='profile')

urlpatterns = [
    # Authentication
    path('register/', RegisterView.as_view(), name='register'),
    path('merchant/register/', MerchantRegisterView.as_view(), name='merchant-register'),
    path('login/', TokenObtainPairView.as_view(), name='token-obtain-pair'),
    path('refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    
    # User management
    path('me/', UserProfileView.as_view(), name='user-profile'),
    path('merchant/me/', MerchantProfileView.as_view(), name='merchant-profile'),
    path('merchant/regenerate-key/', RegenerateApiKeyView.as_view(), name='regenerate-api-key'),
    
    # Profiles (measurements)
    path('', include(router.urls)),
]
