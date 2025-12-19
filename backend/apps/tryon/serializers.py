"""
Serializers for tryon app.
"""

from rest_framework import serializers
from .models import TryOn, Event


class TryOnCreateSerializer(serializers.Serializer):
    """Serializer for creating a try-on request."""
    product_id = serializers.UUIDField()
    profile_id = serializers.UUIDField(required=False, allow_null=True)
    requested_size = serializers.CharField(max_length=20)
    image_url = serializers.URLField(required=False, allow_blank=True)
    measurements = serializers.DictField(required=False, default=dict)
    
    def validate_measurements(self, value):
        """Validate measurement fields."""
        allowed_keys = {'height_cm', 'chest_cm', 'shoulder_cm', 'waist_cm', 'hip_cm'}
        for key in value.keys():
            if key not in allowed_keys:
                raise serializers.ValidationError(f"Unknown measurement: {key}")
            if not isinstance(value[key], (int, float)):
                raise serializers.ValidationError(f"{key} must be a number")
        return value


class TryOnSerializer(serializers.ModelSerializer):
    """Serializer for try-on results."""
    product_title = serializers.CharField(source='product.title', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_image = serializers.SerializerMethodField()
    
    class Meta:
        model = TryOn
        fields = [
            'id', 'product', 'product_title', 'product_sku', 'product_image',
            'requested_size', 'image_url', 'measurements',
            'status', 'fit_score', 'recommended_size', 'verdict',
            'warnings', 'preview_url', 'explanation',
            'processing_time_ms', 'created_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'status', 'fit_score', 'recommended_size', 'verdict',
            'warnings', 'preview_url', 'explanation', 'processing_time_ms',
            'created_at', 'completed_at'
        ]

    def get_product_image(self, obj):
        if obj.product.images:
            return obj.product.images[0]
        return None


class TryOnListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for try-on lists."""
    product_title = serializers.CharField(source='product.title', read_only=True)
    
    class Meta:
        model = TryOn
        fields = [
            'id', 'product_title', 'requested_size', 'status',
            'fit_score', 'recommended_size', 'verdict',
            'preview_url', 'created_at'
        ]


class EventSerializer(serializers.ModelSerializer):
    """Serializer for analytics events."""
    
    class Meta:
        model = Event
        fields = ['id', 'event_type', 'tryon', 'user', 'product', 'payload', 'created_at']
        read_only_fields = ['id', 'created_at']
