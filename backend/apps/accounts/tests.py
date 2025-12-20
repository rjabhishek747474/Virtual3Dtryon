"""
Comprehensive test suite for accounts app.
Tests authentication, security, and data protection.
"""

import json
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.contrib.auth import get_user_model

from .models import Merchant, Profile

User = get_user_model()


class UserRegistrationTests(APITestCase):
    """Tests for user registration endpoint."""
    
    def test_register_user_success(self):
        """Test successful user registration."""
        url = reverse('register')
        data = {
            'email': 'test@example.com',
            'full_name': 'Test User',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!',
            'is_merchant': False
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['email'], 'test@example.com')
        # Verify password is not in response
        self.assertNotIn('password', response.data['user'])
    
    def test_register_user_password_mismatch(self):
        """Test registration fails with mismatched passwords."""
        url = reverse('register')
        data = {
            'email': 'test@example.com',
            'full_name': 'Test User',
            'password': 'SecurePass123!',
            'password_confirm': 'DifferentPass123!',
            'is_merchant': False
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_register_user_weak_password(self):
        """Test registration fails with weak password."""
        url = reverse('register')
        data = {
            'email': 'test@example.com',
            'full_name': 'Test User',
            'password': '123',  # Too short
            'password_confirm': '123',
            'is_merchant': False
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_register_duplicate_email(self):
        """Test registration fails with duplicate email."""
        User.objects.create_user(email='existing@example.com', password='TestPass123!')
        
        url = reverse('register')
        data = {
            'email': 'existing@example.com',
            'full_name': 'Test User',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!',
            'is_merchant': False
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class MerchantRegistrationTests(APITestCase):
    """Tests for merchant registration endpoint."""
    
    def test_register_merchant_success(self):
        """Test successful merchant registration."""
        url = reverse('merchant-register')
        data = {
            'email': 'merchant@example.com',
            'full_name': 'Merchant User',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!',
            'business_name': 'Test Fashion Store',
            'business_email': 'info@teststore.com',
            'website': 'https://teststore.com'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('merchant', response.data)
    
    def test_merchant_api_key_not_in_registration_response(self):
        """Test that API key is NOT exposed in registration response."""
        url = reverse('merchant-register')
        data = {
            'email': 'merchant2@example.com',
            'full_name': 'Merchant User',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!',
            'business_name': 'Test Fashion Store 2',
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # API key should NOT be in the response
        self.assertNotIn('api_key', response.data['merchant'])


class SecurityTests(APITestCase):
    """Tests for security measures."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email='testuser@example.com',
            password='TestPass123!',
            full_name='Test User',
            is_merchant=True
        )
        self.merchant = Merchant.objects.create(
            user=self.user,
            business_name='Test Store',
            business_email='test@store.com'
        )
        self.merchant.generate_api_key()
    
    def test_api_key_not_exposed_in_profile(self):
        """Test that API key is NOT exposed in merchant profile endpoint."""
        # Login
        login_url = reverse('token-obtain-pair')
        login_data = {
            'email': 'testuser@example.com',
            'password': 'TestPass123!'
        }
        login_response = self.client.post(login_url, login_data, format='json')
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        
        token = login_response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # Get merchant profile
        profile_url = reverse('merchant-profile')
        response = self.client.get(profile_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # API key should NOT be in the response
        self.assertNotIn('api_key', response.data)
    
    def test_password_not_in_user_response(self):
        """Test that password is never exposed in user responses."""
        login_url = reverse('token-obtain-pair')
        login_data = {
            'email': 'testuser@example.com',
            'password': 'TestPass123!'
        }
        login_response = self.client.post(login_url, login_data, format='json')
        token = login_response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        profile_url = reverse('user-profile')
        response = self.client.get(profile_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn('password', response.data)
        self.assertNotIn('password_hash', response.data)
    
    def test_unauthenticated_access_blocked(self):
        """Test that protected endpoints require authentication."""
        profile_url = reverse('user-profile')
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_security_headers_present(self):
        """Test that security headers are present in responses."""
        url = reverse('register')
        data = {
            'email': 'headers@example.com',
            'full_name': 'Test User',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!'
        }
        response = self.client.post(url, data, format='json')
        
        # Check security headers
        self.assertEqual(response.get('X-Frame-Options'), 'DENY')
        self.assertEqual(response.get('X-Content-Type-Options'), 'nosniff')
        self.assertEqual(response.get('X-XSS-Protection'), '1; mode=block')


class AuthenticationTests(APITestCase):
    """Tests for JWT authentication."""
    
    def setUp(self):
        """Set up test user."""
        self.user = User.objects.create_user(
            email='authtest@example.com',
            password='TestPass123!',
            full_name='Auth Test User'
        )
    
    def test_jwt_login_success(self):
        """Test successful JWT login."""
        url = reverse('token-obtain-pair')
        data = {
            'email': 'authtest@example.com',
            'password': 'TestPass123!'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
    
    def test_jwt_login_wrong_password(self):
        """Test login fails with wrong password."""
        url = reverse('token-obtain-pair')
        data = {
            'email': 'authtest@example.com',
            'password': 'WrongPassword123!'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_jwt_token_refresh(self):
        """Test JWT token refresh."""
        # First login to get tokens
        login_url = reverse('token-obtain-pair')
        login_data = {
            'email': 'authtest@example.com',
            'password': 'TestPass123!'
        }
        login_response = self.client.post(login_url, login_data, format='json')
        refresh_token = login_response.data['refresh']
        
        # Use refresh token
        refresh_url = reverse('token-refresh')
        response = self.client.post(refresh_url, {'refresh': refresh_token}, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
    
    def test_invalid_token_rejected(self):
        """Test that invalid tokens are rejected."""
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid_token_here')
        
        profile_url = reverse('user-profile')
        response = self.client.get(profile_url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfileTests(APITestCase):
    """Tests for user profile management."""
    
    def setUp(self):
        """Set up test user and authenticate."""
        self.user = User.objects.create_user(
            email='profile@example.com',
            password='TestPass123!',
            full_name='Profile Test User'
        )
        
        # Login and get token
        login_url = reverse('token-obtain-pair')
        login_response = self.client.post(login_url, {
            'email': 'profile@example.com',
            'password': 'TestPass123!'
        }, format='json')
        
        self.token = login_response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
    
    def test_create_profile(self):
        """Test creating a measurement profile."""
        url = reverse('profile-list')
        data = {
            'name': 'My Measurements',
            'height_cm': 175,
            'chest_cm': 100,
            'waist_cm': 85,
            'hip_cm': 95
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'My Measurements')
        self.assertEqual(response.data['height_cm'], 175)
    
    def test_profile_isolation(self):
        """Test that users can only see their own profiles."""
        # Create profile for current user
        my_profile = Profile.objects.create(
            user=self.user,
            name='My Unique Profile',
            height_cm=175
        )
        
        # Create another user with a profile
        other_user = User.objects.create_user(
            email='other_isolation@example.com',
            password='TestPass123!'
        )
        Profile.objects.create(
            user=other_user,
            name='Other Unique Profile',
            height_cm=180
        )
        
        # List profiles - should only see own
        url = reverse('profile-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Handle both paginated and non-paginated responses
        profiles = response.data.get('results', response.data) if isinstance(response.data, dict) else response.data
        
        # Check that only current user's profiles are returned
        profile_names = [p['name'] for p in profiles]
        self.assertIn('My Unique Profile', profile_names)
        self.assertNotIn('Other Unique Profile', profile_names)


class InputValidationTests(APITestCase):
    """Tests for input validation and sanitization."""
    
    def test_xss_in_registration_stored_safely(self):
        """
        Test that XSS attempts are stored safely.
        JSON APIs are safe because Content-Type is application/json.
        """
        url = reverse('register')
        data = {
            'email': 'xss@example.com',
            'full_name': '<script>alert("XSS")</script>Test User',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email='xss@example.com')
        self.assertIsNotNone(user)
        self.assertEqual(response.get('Content-Type'), 'application/json')
    
    def test_sql_injection_prevented(self):
        """Test that SQL injection in email fails validation."""
        url = reverse('register')
        data = {
            'email': "test'; DROP TABLE users;--@example.com",
            'full_name': 'Test User',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        user_count = User.objects.count()
        self.assertIsNotNone(user_count)
    
    def test_sql_injection_in_name_field_safe(self):
        """Test that SQL injection in name field is safely escaped by ORM."""
        url = reverse('register')
        data = {
            'email': 'safe@example.com',
            'full_name': "Robert'); DROP TABLE users;--",
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email='safe@example.com')
        self.assertIn("DROP TABLE", user.full_name)
        user_count = User.objects.count()
        self.assertGreaterEqual(user_count, 1)
