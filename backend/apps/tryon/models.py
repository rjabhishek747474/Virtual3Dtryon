"""
TryOn and Event models for MatchFashion.
"""

import uuid
from django.db import models
from apps.accounts.models import User, Profile
from apps.products.models import Product


class TryOn(models.Model):
    """
    Try-on job model tracking fit predictions and preview generation.
    """
    STATUS_CHOICES = [
        ('queued', 'Queued'),
        ('processing', 'Processing'),
        ('done', 'Done'),
        ('failed', 'Failed'),
    ]

    VERDICT_CHOICES = [
        ('buy', 'Buy'),
        ('size_up', 'Size Up'),
        ('size_down', 'Size Down'),
        ('skip', 'Skip'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tryons', null=True, blank=True)
    profile = models.ForeignKey(Profile, on_delete=models.SET_NULL, null=True, blank=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='tryons')
    
    # Request data
    requested_size = models.CharField(max_length=20)
    image_url = models.URLField(blank=True, help_text='User uploaded photo URL')
    
    # Measurements snapshot (in case profile changes)
    measurements = models.JSONField(default=dict, blank=True, help_text='User measurements at time of try-on')
    
    # Results
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued')
    fit_score = models.PositiveIntegerField(null=True, blank=True, help_text='0-100 scale')
    recommended_size = models.CharField(max_length=20, blank=True)
    verdict = models.CharField(max_length=20, choices=VERDICT_CHOICES, blank=True)
    warnings = models.JSONField(default=list, blank=True, help_text='List of fit warnings')
    
    # Preview image
    preview_url = models.URLField(blank=True, help_text='Generated preview image URL')
    
    # Explanation for auditability
    explanation = models.TextField(blank=True, help_text='Human-readable fit explanation')
    rule_triggers = models.JSONField(default=list, blank=True, help_text='Rules that triggered warnings')
    model_version = models.CharField(max_length=50, blank=True, help_text='Size predictor model version')
    
    # Processing time
    processing_time_ms = models.PositiveIntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'tryons'
        verbose_name = 'Try-On'
        verbose_name_plural = 'Try-Ons'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.title} - {self.requested_size} ({self.status})"


class Event(models.Model):
    """
    Analytics event model for tracking user interactions.
    """
    EVENT_TYPES = [
        ('tryon.request', 'Try-On Requested'),
        ('tryon.completed', 'Try-On Completed'),
        ('tryon.failed', 'Try-On Failed'),
        ('add_to_cart', 'Added to Cart'),
        ('purchase.created', 'Purchase Created'),
        ('order.returned', 'Order Returned'),
        ('profile.saved', 'Profile Saved'),
        ('widget.opened', 'Widget Opened'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    
    # References
    tryon = models.ForeignKey(TryOn, on_delete=models.SET_NULL, null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Event data
    payload = models.JSONField(default=dict, blank=True)
    
    # Metadata
    session_id = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'events'
        verbose_name = 'Event'
        verbose_name_plural = 'Events'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.event_type} - {self.created_at}"
