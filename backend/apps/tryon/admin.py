from django.contrib import admin
from .models import TryOn, Event


@admin.register(TryOn)
class TryOnAdmin(admin.ModelAdmin):
    list_display = ['id', 'product', 'requested_size', 'status', 'fit_score', 'verdict', 'created_at']
    list_filter = ['status', 'verdict', 'created_at']
    search_fields = ['product__title', 'user__email']
    readonly_fields = ['id', 'created_at', 'completed_at']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['event_type', 'tryon', 'user', 'product', 'created_at']
    list_filter = ['event_type', 'created_at']
    search_fields = ['user__email', 'product__title']
    readonly_fields = ['id', 'created_at']
