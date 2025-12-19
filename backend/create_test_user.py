"""Script to create a test user for MatchFashion."""
import os
import sys
import django

# Add the backend directory to the path
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.accounts.models import User, Merchant

# Create test user
email = 'test@matchfashion.com'
password = 'TestPassword123!'

try:
    user = User.objects.get(email=email)
    print(f"User already exists: {user.email}")
except User.DoesNotExist:
    user = User.objects.create_user(
        email=email,
        password=password,
        full_name='Test User',
        is_merchant=True
    )
    print(f"Created user: {user.email}")

# Create merchant profile if doesn't exist
try:
    merchant = Merchant.objects.get(user=user)
    print(f"Merchant profile exists: {merchant.business_name}")
except Merchant.DoesNotExist:
    merchant = Merchant.objects.create(
        user=user,
        business_name='Test Fashion Store',
        business_email=email,
        website='https://testfashion.com'
    )
    merchant.generate_api_key()
    print(f"Created merchant: {merchant.business_name}")
    print(f"API Key: {merchant.api_key}")

print("\nTest Credentials:")
print(f"Email: {email}")
print(f"Password: {password}")
