"""
Views for products app.
"""

from rest_framework import viewsets, status, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import action

from .models import Product, ProductSize
from .serializers import (
    ProductSerializer,
    ProductCreateSerializer,
    ProductListSerializer,
    ProductSizeSerializer
)


class IsMerchant(IsAuthenticated):
    """Permission class to check if user is a merchant."""
    
    def has_permission(self, request, view):
        is_auth = super().has_permission(request, view)
        return is_auth and hasattr(request.user, 'merchant_profile')


class ProductViewSet(viewsets.ModelViewSet):
    """
    CRUD operations for products.
    Merchants can manage their own products.
    """
    permission_classes = [IsMerchant]

    def get_queryset(self):
        return Product.objects.filter(
            merchant=self.request.user.merchant_profile
        ).prefetch_related('sizes')

    def get_serializer_class(self):
        if self.action == 'list':
            return ProductListSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return ProductCreateSerializer
        return ProductSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if hasattr(self.request.user, 'merchant_profile'):
            context['merchant'] = self.request.user.merchant_profile
        return context

    @action(detail=True, methods=['post'])
    def toggle_widget(self, request, pk=None):
        """Toggle widget enabled/disabled for a product."""
        product = self.get_object()
        product.widget_enabled = not product.widget_enabled
        product.save()
        return Response({
            'message': f'Widget {"enabled" if product.widget_enabled else "disabled"}',
            'widget_enabled': product.widget_enabled
        })


class ProductSizeViewSet(viewsets.ModelViewSet):
    """
    CRUD operations for product sizes (size chart entries).
    """
    serializer_class = ProductSizeSerializer
    permission_classes = [IsMerchant]

    def get_queryset(self):
        return ProductSize.objects.filter(
            product__merchant=self.request.user.merchant_profile,
            product_id=self.kwargs.get('product_pk')
        )

    def perform_create(self, serializer):
        product = Product.objects.get(
            id=self.kwargs.get('product_pk'),
            merchant=self.request.user.merchant_profile
        )
        serializer.save(product=product)


class PublicProductView(generics.RetrieveAPIView):
    """
    Public endpoint to get product info for widget integration.
    Accessed via API key or public access.
    """
    permission_classes = [AllowAny]
    serializer_class = ProductSerializer
    queryset = Product.objects.filter(is_active=True, widget_enabled=True)
    lookup_field = 'id'
