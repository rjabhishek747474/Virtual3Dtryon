"""
Custom security middleware for MatchFashion API.
"""

import re
import bleach
from django.conf import settings
from django.http import JsonResponse


class SecurityHeadersMiddleware:
    """
    Add security headers to all responses.
    Protects against clickjacking, XSS, MIME-sniffing, and other attacks.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Prevent clickjacking
        response['X-Frame-Options'] = 'DENY'
        
        # Prevent MIME-type sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # Enable XSS filter in older browsers
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions policy (formerly Feature-Policy)
        response['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        # Content Security Policy (basic - adjust as needed)
        if not settings.DEBUG:
            response['Content-Security-Policy'] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' https://fonts.gstatic.com; "
                "connect-src 'self' https:;"
            )
        
        return response


class InputSanitizationMiddleware:
    """
    Sanitize incoming request data to prevent XSS attacks.
    Cleans HTML tags and dangerous content from string inputs.
    """
    
    # Fields that might intentionally contain HTML
    ALLOWED_HTML_FIELDS = {'description', 'content', 'html_content'}
    
    # Basic allowed tags for rich text fields
    ALLOWED_TAGS = ['p', 'br', 'strong', 'em', 'ul', 'ol', 'li', 'a']
    ALLOWED_ATTRIBUTES = {'a': ['href', 'title']}
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        return self.get_response(request)
    
    def _sanitize_value(self, value, field_name=None):
        """Sanitize a single value."""
        if isinstance(value, str):
            # For fields that might contain HTML, use bleach
            if field_name and field_name.lower() in self.ALLOWED_HTML_FIELDS:
                return bleach.clean(
                    value,
                    tags=self.ALLOWED_TAGS,
                    attributes=self.ALLOWED_ATTRIBUTES,
                    strip=True
                )
            # For regular fields, escape HTML completely
            return bleach.clean(value, tags=[], strip=True)
        elif isinstance(value, dict):
            return {k: self._sanitize_value(v, k) for k, v in value.items()}
        elif isinstance(value, list):
            return [self._sanitize_value(v) for v in value]
        return value


class RateLimitExceededMiddleware:
    """
    Handle rate limit exceeded responses with proper JSON format.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Convert rate limit responses to JSON
        if response.status_code == 429:
            return JsonResponse(
                {
                    'error': 'rate_limit_exceeded',
                    'message': 'Too many requests. Please slow down.',
                    'retry_after': response.get('Retry-After', 60)
                },
                status=429
            )
        
        return response


# IP extraction helper for rate limiting
def get_client_ip(request):
    """
    Get client IP address, accounting for proxies.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        # Take the first IP in the chain (original client)
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
    return ip
