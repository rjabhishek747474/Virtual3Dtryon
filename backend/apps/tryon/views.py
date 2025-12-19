"""
Views for tryon app.
"""

from rest_framework import generics, status, viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404

from apps.accounts.models import Profile
from apps.products.models import Product
from .models import TryOn, Event
from .serializers import (
    TryOnCreateSerializer,
    TryOnSerializer,
    TryOnListSerializer,
    EventSerializer
)
from .services import TryOnOrchestrator


class CreateTryOnView(generics.CreateAPIView):
    """
    Create a new try-on job.
    For MVP, processes synchronously. Can be made async with Celery.
    """
    permission_classes = [AllowAny]  # Widget can be used without auth
    serializer_class = TryOnCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        
        # Get product
        product = get_object_or_404(Product, id=data['product_id'], is_active=True)
        
        # Get profile if provided
        profile = None
        measurements = data.get('measurements', {})
        
        if data.get('profile_id') and request.user.is_authenticated:
            try:
                profile = Profile.objects.get(
                    id=data['profile_id'],
                    user=request.user
                )
                # Use profile measurements if not overridden
                if not measurements:
                    measurements = {
                        'height_cm': profile.height_cm,
                        'chest_cm': profile.chest_cm,
                        'shoulder_cm': profile.shoulder_cm,
                        'waist_cm': profile.waist_cm,
                        'hip_cm': profile.hip_cm,
                    }
            except Profile.DoesNotExist:
                pass
        
        # Create TryOn record
        tryon = TryOn.objects.create(
            user=request.user if request.user.is_authenticated else None,
            profile=profile,
            product=product,
            requested_size=data['requested_size'],
            image_url=data.get('image_url', ''),
            measurements=measurements,
            status='processing'
        )
        
        # Log event
        Event.objects.create(
            event_type='tryon.request',
            tryon=tryon,
            user=request.user if request.user.is_authenticated else None,
            product=product,
            payload={'requested_size': data['requested_size']}
        )
        
        # Process try-on (synchronous for MVP)
        try:
            orchestrator = TryOnOrchestrator()
            tryon = orchestrator.process_tryon(tryon)
            
            # Log completion event
            Event.objects.create(
                event_type='tryon.completed',
                tryon=tryon,
                user=request.user if request.user.is_authenticated else None,
                product=product,
                payload={
                    'fit_score': tryon.fit_score,
                    'recommended_size': tryon.recommended_size
                }
            )
            
            return Response(
                TryOnSerializer(tryon).data,
                status=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            # Log failure event
            Event.objects.create(
                event_type='tryon.failed',
                tryon=tryon,
                user=request.user if request.user.is_authenticated else None,
                product=product,
                payload={'error': str(e)}
            )
            
            return Response(
                {'error': 'Try-on processing failed', 'job_id': str(tryon.id)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class GetTryOnView(generics.RetrieveAPIView):
    """Get try-on result by ID."""
    permission_classes = [AllowAny]
    serializer_class = TryOnSerializer
    queryset = TryOn.objects.all()
    lookup_field = 'id'


class UserTryOnListView(generics.ListAPIView):
    """List try-ons for authenticated user."""
    permission_classes = [IsAuthenticated]
    serializer_class = TryOnListSerializer

    def get_queryset(self):
        return TryOn.objects.filter(user=self.request.user).select_related('product')


class MerchantTryOnViewSet(viewsets.ReadOnlyModelViewSet):
    """Merchant view of try-ons for their products."""
    permission_classes = [IsAuthenticated]
    serializer_class = TryOnListSerializer

    def get_queryset(self):
        if not hasattr(self.request.user, 'merchant_profile'):
            return TryOn.objects.none()
        
        return TryOn.objects.filter(
            product__merchant=self.request.user.merchant_profile
        ).select_related('product')
