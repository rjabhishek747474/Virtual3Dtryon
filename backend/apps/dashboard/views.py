"""
Views for dashboard app - analytics and reporting.
"""

import csv
from datetime import timedelta
from django.utils import timezone
from django.http import HttpResponse
from django.db.models import Count, Avg, Q
from django.db.models.functions import TruncDate
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.products.models import Product
from apps.tryon.models import TryOn, Event


class IsMerchant(IsAuthenticated):
    """Permission class to check if user is a merchant."""
    
    def has_permission(self, request, view):
        is_auth = super().has_permission(request, view)
        return is_auth and hasattr(request.user, 'merchant_profile')


class DashboardOverviewView(APIView):
    """
    Get dashboard overview metrics for a merchant.
    """
    permission_classes = [IsMerchant]

    def get(self, request):
        merchant = request.user.merchant_profile
        
        # Date range (default: last 30 days)
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Get merchant's products
        product_ids = Product.objects.filter(merchant=merchant).values_list('id', flat=True)
        
        # Try-on metrics
        tryons = TryOn.objects.filter(
            product_id__in=product_ids,
            created_at__gte=start_date
        )
        
        total_tryons = tryons.count()
        completed_tryons = tryons.filter(status='done').count()
        avg_fit_score = tryons.filter(status='done').aggregate(avg=Avg('fit_score'))['avg'] or 0
        avg_processing_time = tryons.filter(status='done').aggregate(avg=Avg('processing_time_ms'))['avg'] or 0
        
        # Verdict breakdown
        verdict_counts = tryons.filter(status='done').values('verdict').annotate(count=Count('id'))
        verdicts = {v['verdict']: v['count'] for v in verdict_counts}
        
        # Daily try-ons (for chart)
        daily_tryons = tryons.annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(count=Count('id')).order_by('date')
        
        # Product stats
        products = Product.objects.filter(merchant=merchant)
        total_products = products.count()
        widget_enabled = products.filter(widget_enabled=True).count()
        
        return Response({
            'period_days': days,
            'metrics': {
                'total_tryons': total_tryons,
                'completed_tryons': completed_tryons,
                'completion_rate': (completed_tryons / total_tryons * 100) if total_tryons > 0 else 0,
                'avg_fit_score': round(avg_fit_score, 1),
                'avg_processing_time_ms': round(avg_processing_time, 0),
            },
            'verdicts': {
                'buy': verdicts.get('buy', 0),
                'size_up': verdicts.get('size_up', 0),
                'size_down': verdicts.get('size_down', 0),
                'skip': verdicts.get('skip', 0),
            },
            'products': {
                'total': total_products,
                'widget_enabled': widget_enabled,
            },
            'daily_tryons': list(daily_tryons)
        })


class ProductAnalyticsView(APIView):
    """
    Get analytics for a specific product.
    """
    permission_classes = [IsMerchant]

    def get(self, request, product_id):
        merchant = request.user.merchant_profile
        
        try:
            product = Product.objects.get(id=product_id, merchant=merchant)
        except Product.DoesNotExist:
            return Response(
                {'error': 'Product not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        tryons = TryOn.objects.filter(product=product, created_at__gte=start_date)
        
        # Size distribution
        size_counts = tryons.values('requested_size').annotate(count=Count('id')).order_by('-count')
        
        # Recommended size distribution
        recommended_counts = tryons.filter(status='done').values('recommended_size').annotate(count=Count('id'))
        
        # Warning frequency
        # Note: This is a simplified version - in production you'd use array_agg or similar
        warnings_count = tryons.filter(status='done').exclude(warnings=[]).count()
        
        return Response({
            'product_id': str(product.id),
            'product_title': product.title,
            'period_days': days,
            'total_tryons': tryons.count(),
            'size_distribution': list(size_counts),
            'recommended_sizes': list(recommended_counts),
            'tryons_with_warnings': warnings_count,
        })


class ExportTryOnsView(APIView):
    """
    Export try-ons as CSV.
    """
    permission_classes = [IsMerchant]

    def get(self, request):
        merchant = request.user.merchant_profile
        
        # Date range
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Get try-ons
        product_ids = Product.objects.filter(merchant=merchant).values_list('id', flat=True)
        tryons = TryOn.objects.filter(
            product_id__in=product_ids,
            created_at__gte=start_date
        ).select_related('product')
        
        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="tryons_export_{timezone.now().date()}.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Product SKU', 'Product Title', 'Requested Size',
            'Recommended Size', 'Fit Score', 'Verdict', 'Status',
            'Warnings', 'Created At', 'Completed At'
        ])
        
        for tryon in tryons:
            writer.writerow([
                str(tryon.id),
                tryon.product.sku,
                tryon.product.title,
                tryon.requested_size,
                tryon.recommended_size,
                tryon.fit_score,
                tryon.verdict,
                tryon.status,
                '; '.join(tryon.warnings) if tryon.warnings else '',
                tryon.created_at.isoformat(),
                tryon.completed_at.isoformat() if tryon.completed_at else ''
            ])
        
        return response


class EventsAnalyticsView(APIView):
    """
    Get event analytics.
    """
    permission_classes = [IsMerchant]

    def get(self, request):
        merchant = request.user.merchant_profile
        
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        product_ids = Product.objects.filter(merchant=merchant).values_list('id', flat=True)
        
        events = Event.objects.filter(
            product_id__in=product_ids,
            created_at__gte=start_date
        )
        
        # Event type breakdown
        event_counts = events.values('event_type').annotate(count=Count('id'))
        
        return Response({
            'period_days': days,
            'events': list(event_counts)
        })
