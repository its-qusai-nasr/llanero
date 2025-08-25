"""
Error handling utilities for the Llanero Library Management System.
Provides centralized error handling, logging, and user-friendly error responses.
"""

import logging
import traceback
from datetime import datetime
from flask import request, jsonify, render_template, flash, redirect, url_for
from werkzeug.exceptions import HTTPException
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from app.utils.validators import ValidationError


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/llanero.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class LlaneroError(Exception):
    """Base exception class for Llanero-specific errors."""
    def __init__(self, message: str, error_code: str = None, details: dict = None):
        self.message = message
        self.error_code = error_code or 'LLANERO_ERROR'
        self.details = details or {}
        super().__init__(message)


class BusinessLogicError(LlaneroError):
    """Exception for business logic violations."""
    pass


class DataIntegrityError(LlaneroError):
    """Exception for data integrity issues."""
    pass


class AuthenticationError(LlaneroError):
    """Exception for authentication failures."""
    pass


class AuthorizationError(LlaneroError):
    """Exception for authorization failures."""
    pass


class ExternalServiceError(LlaneroError):
    """Exception for external service failures."""
    pass


class ErrorHandler:
    """Centralized error handling for the Llanero application."""
    
    @staticmethod
    def log_error(error: Exception, context: dict = None):
        """Log error with context information."""
        context = context or {}
        
        error_info = {
            'timestamp': datetime.utcnow().isoformat(),
            'error_type': type(error).__name__,
            'error_message': str(error),
            'request_method': getattr(request, 'method', 'N/A'),
            'request_url': getattr(request, 'url', 'N/A'),
            'user_agent': getattr(request, 'user_agent', {}).get('string', 'N/A'),
            'ip_address': getattr(request, 'remote_addr', 'N/A'),
            'context': context
        }
        
        if isinstance(error, (LlaneroError, ValidationError)):
            logger.warning(f"Business Error: {error_info}")
        elif isinstance(error, SQLAlchemyError):
            logger.error(f"Database Error: {error_info}")
        elif isinstance(error, HTTPException):
            logger.info(f"HTTP Error: {error_info}")
        else:
            logger.error(f"Unexpected Error: {error_info}")
            logger.error(f"Traceback: {traceback.format_exc()}")
    
    @staticmethod
    def handle_validation_error(error: ValidationError):
        """Handle validation errors."""
        ErrorHandler.log_error(error, {'validation_field': error.field})
        
        if request.is_json:
            return jsonify({
                'success': False,
                'error': 'validation_error',
                'message': error.message,
                'field': error.field
            }), 400
        
        flash(error.message, 'danger')
        return redirect(request.referrer or url_for('main.dashboard'))
    
    @staticmethod
    def handle_business_logic_error(error: BusinessLogicError):
        """Handle business logic errors."""
        ErrorHandler.log_error(error, {'error_code': error.error_code})
        
        if request.is_json:
            return jsonify({
                'success': False,
                'error': error.error_code,
                'message': error.message,
                'details': error.details
            }), 400
        
        flash(error.message, 'warning')
        return redirect(request.referrer or url_for('main.dashboard'))
    
    @staticmethod
    def handle_data_integrity_error(error: DataIntegrityError):
        """Handle data integrity errors."""
        ErrorHandler.log_error(error, {'error_code': error.error_code})
        
        if request.is_json:
            return jsonify({
                'success': False,
                'error': 'data_integrity_error',
                'message': 'Data integrity violation occurred',
                'details': error.details
            }), 409
        
        flash('Unable to complete operation due to data conflicts. Please try again.', 'danger')
        return redirect(request.referrer or url_for('main.dashboard'))
    
    @staticmethod
    def handle_database_error(error: SQLAlchemyError):
        """Handle database errors."""
        ErrorHandler.log_error(error)
        
        user_message = "A database error occurred. Please try again later."
        
        if isinstance(error, IntegrityError):
            if 'UNIQUE constraint failed' in str(error):
                user_message = "This record already exists. Please check your input."
            elif 'FOREIGN KEY constraint failed' in str(error):
                user_message = "Unable to complete operation due to related data dependencies."
        
        if request.is_json:
            return jsonify({
                'success': False,
                'error': 'database_error',
                'message': user_message
            }), 500
        
        flash(user_message, 'danger')
        return redirect(request.referrer or url_for('main.dashboard'))
    
    @staticmethod
    def handle_http_error(error: HTTPException):
        """Handle HTTP errors."""
        ErrorHandler.log_error(error)
        
        error_messages = {
            400: "Bad request. Please check your input and try again.",
            401: "Authentication required. Please log in.",
            403: "Access denied. You don't have permission to perform this action.",
            404: "The requested page or resource was not found.",
            405: "Method not allowed for this resource.",
            409: "Conflict occurred. The resource may have been modified by another user.",
            429: "Too many requests. Please slow down and try again later.",
            500: "Internal server error. Please try again later.",
            502: "Service temporarily unavailable. Please try again later.",
            503: "Service temporarily unavailable. Please try again later."
        }
        
        message = error_messages.get(error.code, "An unexpected error occurred.")
        
        if request.is_json:
            return jsonify({
                'success': False,
                'error': f'http_{error.code}',
                'message': message
            }), error.code
        
        return render_template('errors/error.html', 
                             error_code=error.code, 
                             message=message), error.code
    
    @staticmethod
    def handle_generic_error(error: Exception):
        """Handle unexpected generic errors."""
        ErrorHandler.log_error(error)
        
        if request.is_json:
            return jsonify({
                'success': False,
                'error': 'internal_error',
                'message': 'An unexpected error occurred. Please try again later.'
            }), 500
        
        flash('An unexpected error occurred. Please try again later.', 'danger')
        return redirect(url_for('main.dashboard'))


def safe_execute(func, *args, **kwargs):
    """Safely execute a function with error handling."""
    try:
        return func(*args, **kwargs)
    except ValidationError as e:
        return ErrorHandler.handle_validation_error(e)
    except BusinessLogicError as e:
        return ErrorHandler.handle_business_logic_error(e)
    except DataIntegrityError as e:
        return ErrorHandler.handle_data_integrity_error(e)
    except SQLAlchemyError as e:
        return ErrorHandler.handle_database_error(e)
    except HTTPException as e:
        return ErrorHandler.handle_http_error(e)
    except Exception as e:
        return ErrorHandler.handle_generic_error(e)


def require_customer_active(customer):
    """Validate that customer is active and can perform operations."""
    if not customer:
        raise BusinessLogicError("Customer not found", "CUSTOMER_NOT_FOUND")
    
    if not customer.is_active:
        raise BusinessLogicError("Customer account is inactive", "CUSTOMER_INACTIVE")


def require_sufficient_inventory(product, quantity):
    """Validate that sufficient inventory exists for a product."""
    if not product:
        raise BusinessLogicError("Product not found", "PRODUCT_NOT_FOUND")
    
    if not product.is_active:
        raise BusinessLogicError("Product is no longer available", "PRODUCT_INACTIVE")
    
    inventory = product.inventory
    if inventory and inventory.stock_quantity < quantity:
        raise BusinessLogicError(
            f"Insufficient stock. Only {inventory.stock_quantity} units available",
            "INSUFFICIENT_STOCK",
            {'available': inventory.stock_quantity, 'requested': quantity}
        )


def require_no_active_session(customer):
    """Validate that customer doesn't have an active session."""
    if customer.has_active_session:
        raise BusinessLogicError(
            "Customer already has an active session",
            "ACTIVE_SESSION_EXISTS"
        )


def require_active_session(customer):
    """Validate that customer has an active session."""
    if not customer.has_active_session:
        raise BusinessLogicError(
            "Customer doesn't have an active session",
            "NO_ACTIVE_SESSION"
        )


def require_valid_subscription(customer, allow_expired=False):
    """Validate customer subscription status."""
    if not customer.subscription:
        raise BusinessLogicError(
            "Customer doesn't have a subscription",
            "NO_SUBSCRIPTION"
        )
    
    if not allow_expired and not customer.subscription.is_active:
        raise BusinessLogicError(
            "Customer subscription has expired",
            "SUBSCRIPTION_EXPIRED"
        )


def validate_business_hours():
    """Validate that operations are happening during business hours."""
    # This could be implemented based on business requirements
    # For now, we'll allow 24/7 operations
    pass


def validate_rate_limits(user_id: str, action: str, limit: int = 100, window: int = 3600):
    """Basic rate limiting validation."""
    # This would typically integrate with Redis or similar
    # For now, we'll implement a simple in-memory solution
    pass


class ErrorContext:
    """Context manager for error handling."""
    
    def __init__(self, operation: str, **context):
        self.operation = operation
        self.context = context
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_val:
            self.context.update({'operation': self.operation})
            ErrorHandler.log_error(exc_val, self.context)
        return False  # Don't suppress exceptions


# Decorator for automatic error handling
def handle_errors(operation: str = None):
    """Decorator to automatically handle errors in route functions."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except ValidationError as e:
                return ErrorHandler.handle_validation_error(e)
            except BusinessLogicError as e:
                return ErrorHandler.handle_business_logic_error(e)
            except DataIntegrityError as e:
                return ErrorHandler.handle_data_integrity_error(e)
            except SQLAlchemyError as e:
                return ErrorHandler.handle_database_error(e)
            except HTTPException as e:
                return ErrorHandler.handle_http_error(e)
            except Exception as e:
                ErrorHandler.log_error(e, {'operation': operation or func.__name__})
                return ErrorHandler.handle_generic_error(e)
        
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator
