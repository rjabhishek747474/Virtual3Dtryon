from django.contrib import admin
from .models import Product, ProductSize


class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['title', 'sku', 'merchant', 'category', 'widget_enabled', 'is_active', 'created_at']
    list_filter = ['category', 'widget_enabled', 'is_active', 'merchant']
    search_fields = ['title', 'sku', 'brand']
    inlines = [ProductSizeInline]


@admin.register(ProductSize)
class ProductSizeAdmin(admin.ModelAdmin):
    list_display = ['product', 'size_label', 'chest_cm', 'waist_cm', 'in_stock']
    list_filter = ['in_stock', 'fit_type']
    search_fields = ['product__title', 'size_label']
