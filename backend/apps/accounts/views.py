"""
Views for accounts app - authentication and profile management.
"""

from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model

from .models import Merchant, Profile
from .serializers import (
    UserRegistrationSerializer,
    UserSerializer,
    MerchantSerializer,
    MerchantRegistrationSerializer,
    ProfileSerializer
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """User registration endpoint."""
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = UserRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({
            'message': 'User created successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)


class MerchantRegisterView(generics.CreateAPIView):
    """Merchant registration endpoint."""
    permission_classes = [AllowAny]
    serializer_class = MerchantRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        merchant = serializer.save()
        return Response({
            'message': 'Merchant account created successfully',
            'merchant': MerchantSerializer(merchant).data
        }, status=status.HTTP_201_CREATED)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Get or update current user profile."""
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class MerchantProfileView(generics.RetrieveUpdateAPIView):
    """Get or update merchant profile."""
    serializer_class = MerchantSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user.merchant_profile


class RegenerateApiKeyView(generics.GenericAPIView):
    """Regenerate merchant API key."""
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        if not hasattr(request.user, 'merchant_profile'):
            return Response(
                {'error': 'Only merchants can regenerate API keys'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        merchant = request.user.merchant_profile
        new_key = merchant.generate_api_key()
        return Response({
            'message': 'API key regenerated successfully',
            'api_key': new_key
        })


class ProfileViewSet(viewsets.ModelViewSet):
    """CRUD operations for user measurement profiles."""
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Profile.objects.filter(user=self.request.user)

    @action(detail=True, methods=['delete'])
    def delete_with_data(self, request, pk=None):
        """Delete profile and associated data (GDPR compliance)."""
        profile = self.get_object()
        # TODO: Add audit logging here
        profile.delete()
        return Response({'message': 'Profile deleted successfully'}, status=status.HTTP_204_NO_CONTENT)
