"""
Serializers for accounts app.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import Merchant, Profile

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'full_name', 'password', 'password_confirm', 'is_merchant']

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user details."""
    
    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'is_merchant', 'created_at']
        read_only_fields = ['id', 'email', 'created_at']


class MerchantSerializer(serializers.ModelSerializer):
    """
    Serializer for merchant profile.
    Note: api_key is intentionally excluded to prevent exposure.
    Merchants can only see their API key when regenerating it.
    """
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Merchant
        fields = ['id', 'user', 'business_name', 'business_email', 'website', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class MerchantRegistrationSerializer(serializers.Serializer):
    """Combined serializer for merchant registration."""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    full_name = serializers.CharField(max_length=255)
    business_name = serializers.CharField(max_length=255)
    business_email = serializers.EmailField(required=False, allow_blank=True)
    website = serializers.URLField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match'})
        if User.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError({'email': 'User with this email already exists'})
        return attrs

    def create(self, validated_data):
        # Create user
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            full_name=validated_data['full_name'],
            is_merchant=True
        )
        
        # Create merchant profile
        merchant = Merchant.objects.create(
            user=user,
            business_name=validated_data['business_name'],
            business_email=validated_data.get('business_email', ''),
            website=validated_data.get('website', '')
        )
        merchant.generate_api_key()
        
        return merchant


class ProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profiles (measurements)."""
    
    class Meta:
        model = Profile
        fields = [
            'id', 'name', 'height_cm', 'chest_cm', 'shoulder_cm',
            'waist_cm', 'hip_cm', 'skin_tone', 'photo_url',
            'avatar_params', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)
