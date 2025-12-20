"""
Comprehensive test suite for products app.
Tests product CRUD operations, permissions, and size management.
"""

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model

from apps.accounts.models import Merchant
from .models import Product, ProductSize

User = get_user_model()


class ProductPermissionTests(APITestCase):
    """Tests for product access permissions."""
    
    def setUp(self):
        """Set up test data."""
        self.merchant_user = User.objects.create_user(
            email='merchant@test.com',
            password='TestPass123!',
            is_merchant=True
        )
        self.merchant = Merchant.objects.create(
            user=self.merchant_user,
            business_name='Test Store'
        )
        
        self.regular_user = User.objects.create_user(
            email='regular@test.com',
            password='TestPass123!',
            is_merchant=False
        )
        
        self.product = Product.objects.create(
            merchant=self.merchant,
            sku='TEST-001',
            title='Test Product',
            category='tops'
        )
    
    def _login(self, email, password):
        """Helper to login and set credentials."""
        login_url = reverse('token-obtain-pair')
        response = self.client.post(login_url, {
            'email': email,
            'password': password
        }, format='json')
        if response.status_code == 200:
            self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {response.data["access"]}')
            return True
        return False
    
    def test_merchant_can_list_products(self):
        """Test that merchants can list their products."""
        self._login('merchant@test.com', 'TestPass123!')
        url = reverse('product-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_regular_user_cannot_access_products(self):
        """Test that regular users cannot access product management."""
        self._login('regular@test.com', 'TestPass123!')
        url = reverse('product-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_unauthenticated_cannot_manage_products(self):
        """Test that unauthenticated users cannot manage products."""
        url = reverse('product-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProductCRUDTests(APITestCase):
    """Tests for product CRUD operations."""
    
    def setUp(self):
        """Set up test data and authenticate."""
        self.user = User.objects.create_user(
            email='crud_merchant@test.com',
            password='TestPass123!',
            is_merchant=True
        )
        self.merchant = Merchant.objects.create(
            user=self.user,
            business_name='CRUD Test Store'
        )
        
        login_url = reverse('token-obtain-pair')
        response = self.client.post(login_url, {
            'email': 'crud_merchant@test.com',
            'password': 'TestPass123!'
        }, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {response.data["access"]}')
    
    def test_create_product(self):
        """Test creating a new product."""
        url = reverse('product-list')
        data = {
            'sku': 'NEW-001',
            'title': 'New Test Product',
            'category': 'tops',
            'description': 'A test product',
            'brand': 'Test Brand'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['sku'], 'NEW-001')
    
    def test_delete_product(self):
        """Test deleting a product."""
        product = Product.objects.create(
            merchant=self.merchant,
            sku='DELETE-001',
            title='Delete Me',
            category='tops'
        )
        url = reverse('product-detail', kwargs={'pk': product.id})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class PublicProductViewTests(APITestCase):
    """Tests for public product endpoint."""
    
    def setUp(self):
        """Set up test data."""
        user = User.objects.create_user(
            email='public_merchant@test.com',
            password='TestPass123!',
            is_merchant=True
        )
        merchant = Merchant.objects.create(
            user=user,
            business_name='Public Test Store'
        )
        self.active_product = Product.objects.create(
            merchant=merchant,
            sku='PUBLIC-001',
            title='Public Product',
            is_active=True,
            widget_enabled=True
        )
    
    def test_public_can_view_active_product(self):
        """Test that public can view active widget-enabled products."""
        url = reverse('public-product', kwargs={'id': self.active_product.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Public Product')
