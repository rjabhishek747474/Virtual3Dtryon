"""
URL routes for dashboard app.
"""

from django.urls import path
from .views import (
    DashboardOverviewView,
    ProductAnalyticsView,
    ExportTryOnsView,
    EventsAnalyticsView
)

urlpatterns = [
    path('overview/', DashboardOverviewView.as_view(), name='dashboard-overview'),
    path('products/<uuid:product_id>/', ProductAnalyticsView.as_view(), name='product-analytics'),
    path('export/tryons/', ExportTryOnsView.as_view(), name='export-tryons'),
    path('events/', EventsAnalyticsView.as_view(), name='events-analytics'),
]
