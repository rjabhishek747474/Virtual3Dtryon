"""
Comprehensive test suite for tryon app.
Tests try-on creation, retrieval, and security.
"""

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model

from apps.accounts.models import Merchant, Profile
from apps.products.models import Product, ProductSize
from .models import TryOn, Event

User = get_user_model()


class TryOnCreationTests(APITestCase):
    """Tests for try-on creation endpoint."""
    
    def setUp(self):
        """Set up test data."""
        self.merchant_user = User.objects.create_user(
            email='tryon_merchant@test.com',
            password='TestPass123!',
            is_merchant=True
        )
        self.merchant = Merchant.objects.create(
            user=self.merchant_user,
            business_name='TryOn Test Store'
        )
        self.product = Product.objects.create(
            merchant=self.merchant,
            sku='TRYON-001',
            title='Tryon Test Product',
            is_active=True,
            widget_enabled=True
        )
        ProductSize.objects.create(
            product=self.product,
            size_label='M',
            chest_cm=100,
            waist_cm=85
        )
    
    def test_create_tryon_invalid_product(self):
        """Test creating a try-on with invalid product ID."""
        url = reverse('create-tryon')
        data = {
            'product_id': '00000000-0000-0000-0000-000000000000',
            'requested_size': 'M'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_create_tryon_measurement_validation(self):
        """Test that invalid measurements are rejected."""
        url = reverse('create-tryon')
        data = {
            'product_id': str(self.product.id),
            'requested_size': 'M',
            'measurements': {
                'height_cm': 175,
                'invalid_field': 100
            }
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TryOnRetrievalTests(APITestCase):
    """Tests for try-on retrieval endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.merchant_user = User.objects.create_user(
            email='retrieve_merchant@test.com',
            password='TestPass123!',
            is_merchant=True
        )
        self.merchant = Merchant.objects.create(
            user=self.merchant_user,
            business_name='Retrieve Test Store'
        )
        self.product = Product.objects.create(
            merchant=self.merchant,
            sku='RETRIEVE-001',
            title='Retrieve Test Product',
            is_active=True
        )
        
        self.user = User.objects.create_user(
            email='retrieve_user@test.com',
            password='TestPass123!'
        )
        self.tryon = TryOn.objects.create(
            user=self.user,
            product=self.product,
            requested_size='M',
            status='completed',
            fit_score=85.0,
            recommended_size='M'
        )
    
    def test_get_tryon_by_id(self):
        """Test retrieving a try-on by ID."""
        url = reverse('get-tryon', kwargs={'id': self.tryon.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['requested_size'], 'M')
    
    def test_user_tryon_list_requires_auth(self):
        """Test that listing user try-ons requires authentication."""
        url = reverse('user-tryons')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class TryOnSecurityTests(APITestCase):
    """Tests for try-on security measures."""
    
    def setUp(self):
        """Set up test data."""
        self.merchant_user = User.objects.create_user(
            email='sec_merchant@test.com',
            password='TestPass123!',
            is_merchant=True
        )
        self.merchant = Merchant.objects.create(
            user=self.merchant_user,
            business_name='Security Test Store'
        )
        self.product = Product.objects.create(
            merchant=self.merchant,
            sku='SEC-001',
            title='Security Test Product',
            is_active=True
        )
    
    def test_no_sensitive_user_data_in_response(self):
        """Test that try-on responses don't expose sensitive user data."""
        user = User.objects.create_user(
            email='sensitive@test.com',
            password='TestPass123!'
        )
        tryon = TryOn.objects.create(
            user=user,
            product=self.product,
            requested_size='M',
            status='completed'
        )
        
        url = reverse('get-tryon', kwargs={'id': tryon.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response_str = str(response.data)
        self.assertNotIn('password', response_str.lower())
        self.assertNotIn('api_key', response_str.lower())
