from django.contrib import admin
from .models import User, Merchant, Profile


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['email', 'full_name', 'is_merchant', 'is_active', 'created_at']
    list_filter = ['is_merchant', 'is_active']
    search_fields = ['email', 'full_name']


@admin.register(Merchant)
class MerchantAdmin(admin.ModelAdmin):
    list_display = ['business_name', 'user', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['business_name', 'user__email']


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'name', 'height_cm', 'chest_cm', 'created_at']
    search_fields = ['user__email', 'name']
