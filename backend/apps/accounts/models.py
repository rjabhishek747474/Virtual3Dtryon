"""
User and Merchant models for MatchFashion.
"""

import uuid
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Custom User model with email as the primary identifier.
    Supports both shoppers and merchants.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None  # Remove username field
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    is_merchant = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.email


class Merchant(models.Model):
    """
    Merchant profile linked to a user account.
    Contains business information and API access settings.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='merchant_profile')
    business_name = models.CharField(max_length=255)
    business_email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    api_key = models.CharField(max_length=64, unique=True, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'merchants'
        verbose_name = 'Merchant'
        verbose_name_plural = 'Merchants'

    def __str__(self):
        return self.business_name

    def generate_api_key(self):
        """Generate a new API key for the merchant."""
        import secrets
        self.api_key = secrets.token_hex(32)
        self.save()
        return self.api_key


class Profile(models.Model):
    """
    Shopper profile with saved measurements and avatar parameters.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='profiles')
    name = models.CharField(max_length=100, default='Default Profile')
    
    # Body measurements
    height_cm = models.PositiveIntegerField(null=True, blank=True)
    chest_cm = models.PositiveIntegerField(null=True, blank=True)
    shoulder_cm = models.PositiveIntegerField(null=True, blank=True)
    waist_cm = models.PositiveIntegerField(null=True, blank=True)
    hip_cm = models.PositiveIntegerField(null=True, blank=True)
    
    # Additional attributes
    skin_tone = models.CharField(max_length=50, blank=True)
    photo_url = models.URLField(blank=True)
    
    # Avatar parameters (for 3D rendering in Phase 2)
    avatar_params = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'profiles'
        verbose_name = 'Profile'
        verbose_name_plural = 'Profiles'

    def __str__(self):
        return f"{self.user.email} - {self.name}"
