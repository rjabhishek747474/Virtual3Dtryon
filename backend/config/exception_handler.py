"""
Custom exception handler for MatchFashion API.
Prevents sensitive information leakage in error responses.
"""

import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler that hides implementation details in production.
    
    - In DEBUG mode: Returns detailed error information
    - In Production: Returns generic error messages, logs details server-side
    """
    # Get the standard DRF exception response
    response = exception_handler(exc, context)
    
    # Get view and request info for logging
    view = context.get('view', None)
    request = context.get('request', None)
    
    # Log the exception details server-side
    log_data = {
        'exception': str(exc),
        'exception_type': type(exc).__name__,
        'view': view.__class__.__name__ if view else 'Unknown',
        'path': request.path if request else 'Unknown',
        'method': request.method if request else 'Unknown',
        'user': str(request.user) if request and hasattr(request, 'user') else 'Anonymous',
    }
    
    if response is None:
        # Unhandled exception - log it and return generic 500
        logger.error(f"Unhandled exception: {log_data}", exc_info=True)
        
        if settings.DEBUG:
            # In debug mode, show the actual error
            return Response(
                {
                    'error': 'internal_server_error',
                    'message': str(exc),
                    'type': type(exc).__name__
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        else:
            # In production, hide the details
            return Response(
                {
                    'error': 'internal_server_error',
                    'message': 'An unexpected error occurred. Please try again later.'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    # For handled exceptions, still sanitize in production
    if response.status_code >= 500:
        logger.error(f"Server error: {log_data}")
        
        if not settings.DEBUG:
            response.data = {
                'error': 'server_error',
                'message': 'A server error occurred. Please try again later.'
            }
    elif response.status_code >= 400:
        logger.warning(f"Client error: {log_data}")
        
        # Keep validation errors detailed (they're user-facing)
        # But remove any internal field names that might leak implementation
        if not settings.DEBUG and response.status_code not in [400, 401, 403, 404]:
            response.data = {
                'error': 'request_error',
                'message': 'There was an error processing your request.'
            }
    
    return response
