"""
Serializers for products app.
"""

from rest_framework import serializers
from .models import Product, ProductSize


class ProductSizeSerializer(serializers.ModelSerializer):
    """Serializer for product size entries."""
    
    class Meta:
        model = ProductSize
        fields = [
            'id', 'size_label', 'chest_cm', 'shoulder_cm', 'waist_cm',
            'hip_cm', 'length_cm', 'sleeve_cm', 'fit_type', 'stretch_factor',
            'in_stock', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ProductSerializer(serializers.ModelSerializer):
    """Serializer for products with nested sizes."""
    sizes = ProductSizeSerializer(many=True, read_only=True)
    merchant_name = serializers.CharField(source='merchant.business_name', read_only=True)
    
    class Meta:
        model = Product
        fields = [
            'id', 'merchant', 'merchant_name', 'sku', 'title', 'brand',
            'category', 'description', 'images', 'widget_enabled',
            'is_active', 'sizes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'merchant', 'merchant_name', 'created_at', 'updated_at']


class ProductCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating products with size chart."""
    sizes = ProductSizeSerializer(many=True, required=False)
    
    class Meta:
        model = Product
        fields = [
            'sku', 'title', 'brand', 'category', 'description',
            'images', 'widget_enabled', 'is_active', 'sizes'
        ]

    def create(self, validated_data):
        sizes_data = validated_data.pop('sizes', [])
        merchant = self.context['merchant']
        
        product = Product.objects.create(merchant=merchant, **validated_data)
        
        for size_data in sizes_data:
            ProductSize.objects.create(product=product, **size_data)
        
        return product

    def update(self, instance, validated_data):
        sizes_data = validated_data.pop('sizes', None)
        
        # Update product fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update sizes if provided
        if sizes_data is not None:
            # Clear existing sizes and recreate
            instance.sizes.all().delete()
            for size_data in sizes_data:
                ProductSize.objects.create(product=instance, **size_data)
        
        return instance


class ProductListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for product lists."""
    size_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'id', 'sku', 'title', 'brand', 'category',
            'images', 'widget_enabled', 'is_active', 'size_count', 'created_at'
        ]

    def get_size_count(self, obj):
        return obj.sizes.count()
