"""
Product and ProductSize models for MatchFashion.
"""

import uuid
from django.db import models
from apps.accounts.models import Merchant


class Product(models.Model):
    """
    Product model representing an apparel item.
    Linked to a merchant account.
    """
    CATEGORY_CHOICES = [
        ('tops', 'Tops'),
        ('bottoms', 'Bottoms'),
        ('dresses', 'Dresses'),
        ('outerwear', 'Outerwear'),
        ('activewear', 'Activewear'),
        ('accessories', 'Accessories'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE, related_name='products')
    sku = models.CharField(max_length=100)
    title = models.CharField(max_length=255)
    brand = models.CharField(max_length=100, blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    description = models.TextField(blank=True)
    
    # Product images (JSON array of URLs)
    images = models.JSONField(default=list, blank=True)
    
    # Widget settings
    widget_enabled = models.BooleanField(default=True)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'products'
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        unique_together = ['merchant', 'sku']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.sku})"


class ProductSize(models.Model):
    """
    Size chart entry for a product.
    One product can have multiple size entries (S, M, L, XL, etc.)
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='sizes')
    
    # Size label (S, M, L, XL, XXL, or numeric like 32, 34, etc.)
    size_label = models.CharField(max_length=20)
    
    # Measurements in centimeters
    chest_cm = models.PositiveIntegerField(null=True, blank=True, help_text='Chest circumference in cm')
    shoulder_cm = models.PositiveIntegerField(null=True, blank=True, help_text='Shoulder width in cm')
    waist_cm = models.PositiveIntegerField(null=True, blank=True, help_text='Waist circumference in cm')
    hip_cm = models.PositiveIntegerField(null=True, blank=True, help_text='Hip circumference in cm')
    length_cm = models.PositiveIntegerField(null=True, blank=True, help_text='Garment length in cm')
    sleeve_cm = models.PositiveIntegerField(null=True, blank=True, help_text='Sleeve length in cm')
    
    # Additional fit info
    fit_type = models.CharField(max_length=50, blank=True, help_text='e.g. slim, regular, loose')
    stretch_factor = models.FloatField(default=1.0, help_text='Fabric stretch multiplier (1.0 = no stretch)')
    
    # Stock info
    in_stock = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'product_sizes'
        verbose_name = 'Product Size'
        verbose_name_plural = 'Product Sizes'
        unique_together = ['product', 'size_label']
        ordering = ['size_label']

    def __str__(self):
        return f"{self.product.title} - {self.size_label}"
