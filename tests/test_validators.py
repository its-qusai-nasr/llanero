"""
Tests for validation utilities.
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal

from app.utils.validators import (
    LlaneroValidator, ValidationError, validate_required_fields,
    has_validation_errors, format_validation_errors
)


class TestCustomerValidation:
    """Test customer data validation."""
    
    def test_valid_customer_data(self):
        """Test validation of valid customer data."""
        data = {
            'full_name': 'John Doe',
            'mobile_number': '1234567890',
            'email': 'john@example.com'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert not has_validation_errors(errors)
    
    def test_missing_full_name(self):
        """Test validation with missing full name."""
        data = {
            'mobile_number': '1234567890',
            'email': 'john@example.com'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'full_name' in errors
        assert 'Full name is required' in errors['full_name']
    
    def test_short_full_name(self):
        """Test validation with too short full name."""
        data = {
            'full_name': 'J',
            'mobile_number': '1234567890'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'full_name' in errors
        assert 'Full name must be at least 2 characters' in errors['full_name']
    
    def test_long_full_name(self):
        """Test validation with too long full name."""
        data = {
            'full_name': 'A' * 101,
            'mobile_number': '1234567890'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'full_name' in errors
        assert 'Full name cannot exceed 100 characters' in errors['full_name']
    
    def test_invalid_full_name_characters(self):
        """Test validation with invalid characters in full name."""
        data = {
            'full_name': 'John@Doe123',
            'mobile_number': '1234567890'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'full_name' in errors
    
    def test_missing_mobile_number(self):
        """Test validation with missing mobile number."""
        data = {
            'full_name': 'John Doe',
            'email': 'john@example.com'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'mobile_number' in errors
        assert 'Mobile number is required' in errors['mobile_number']
    
    def test_invalid_mobile_number(self):
        """Test validation with invalid mobile number."""
        data = {
            'full_name': 'John Doe',
            'mobile_number': '123'  # Too short
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'mobile_number' in errors
        assert 'Mobile number must be 10-15 digits' in errors['mobile_number']
    
    def test_valid_mobile_with_formatting(self):
        """Test validation accepts formatted mobile numbers."""
        data = {
            'full_name': 'John Doe',
            'mobile_number': '+1 (234) 567-8900'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'mobile_number' not in errors
    
    def test_invalid_email(self):
        """Test validation with invalid email."""
        data = {
            'full_name': 'John Doe',
            'mobile_number': '1234567890',
            'email': 'invalid-email'
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'email' in errors
        assert 'Please enter a valid email address' in errors['email']
    
    def test_empty_email_is_valid(self):
        """Test that empty email is valid (optional field)."""
        data = {
            'full_name': 'John Doe',
            'mobile_number': '1234567890',
            'email': ''
        }
        errors = LlaneroValidator.validate_customer_data(data)
        assert 'email' not in errors


class TestSubscriptionValidation:
    """Test subscription data validation."""
    
    def test_valid_subscription_data(self):
        """Test validation of valid subscription data."""
        data = {
            'subscription_type': 'monthly',
            'start_date': (date.today() + timedelta(days=1)).strftime('%Y-%m-%d'),
            'rate': '80.00'
        }
        errors = LlaneroValidator.validate_subscription_data(data)
        assert not has_validation_errors(errors)
    
    def test_missing_subscription_type(self):
        """Test validation with missing subscription type."""
        data = {
            'start_date': date.today().strftime('%Y-%m-%d'),
            'rate': '80.00'
        }
        errors = LlaneroValidator.validate_subscription_data(data)
        assert 'subscription_type' in errors
    
    def test_invalid_subscription_type(self):
        """Test validation with invalid subscription type."""
        data = {
            'subscription_type': 'daily',  # Not valid
            'start_date': date.today().strftime('%Y-%m-%d'),
            'rate': '80.00'
        }
        errors = LlaneroValidator.validate_subscription_data(data)
        assert 'subscription_type' in errors
    
    def test_past_start_date(self):
        """Test validation with past start date."""
        data = {
            'subscription_type': 'monthly',
            'start_date': (date.today() - timedelta(days=1)).strftime('%Y-%m-%d'),
            'rate': '80.00'
        }
        errors = LlaneroValidator.validate_subscription_data(data)
        assert 'start_date' in errors
        assert 'Start date cannot be in the past' in errors['start_date']
    
    def test_invalid_date_format(self):
        """Test validation with invalid date format."""
        data = {
            'subscription_type': 'monthly',
            'start_date': '2024/01/15',  # Wrong format
            'rate': '80.00'
        }
        errors = LlaneroValidator.validate_subscription_data(data)
        assert 'start_date' in errors
    
    def test_negative_rate(self):
        """Test validation with negative rate."""
        data = {
            'subscription_type': 'monthly',
            'start_date': date.today().strftime('%Y-%m-%d'),
            'rate': '-10.00'
        }
        errors = LlaneroValidator.validate_subscription_data(data)
        assert 'rate' in errors
        assert 'Rate must be greater than 0' in errors['rate']
    
    def test_excessive_rate(self):
        """Test validation with excessive rate."""
        data = {
            'subscription_type': 'monthly',
            'start_date': date.today().strftime('%Y-%m-%d'),
            'rate': '10000.00'
        }
        errors = LlaneroValidator.validate_subscription_data(data)
        assert 'rate' in errors


class TestProductValidation:
    """Test product data validation."""
    
    def test_valid_product_data(self):
        """Test validation of valid product data."""
        data = {
            'name': 'Coffee',
            'price': '3.50',
            'category': 'beverages',
            'description': 'Fresh coffee'
        }
        errors = LlaneroValidator.validate_product_data(data)
        assert not has_validation_errors(errors)
    
    def test_missing_product_name(self):
        """Test validation with missing product name."""
        data = {
            'price': '3.50',
            'category': 'beverages'
        }
        errors = LlaneroValidator.validate_product_data(data)
        assert 'name' in errors
    
    def test_missing_price(self):
        """Test validation with missing price."""
        data = {
            'name': 'Coffee',
            'category': 'beverages'
        }
        errors = LlaneroValidator.validate_product_data(data)
        assert 'price' in errors
    
    def test_negative_price(self):
        """Test validation with negative price."""
        data = {
            'name': 'Coffee',
            'price': '-1.00',
            'category': 'beverages'
        }
        errors = LlaneroValidator.validate_product_data(data)
        assert 'price' in errors
        assert 'Price cannot be negative' in errors['price']
    
    def test_excessive_price(self):
        """Test validation with excessive price."""
        data = {
            'name': 'Coffee',
            'price': '1000.00',
            'category': 'beverages'
        }
        errors = LlaneroValidator.validate_product_data(data)
        assert 'price' in errors
    
    def test_invalid_category(self):
        """Test validation with invalid category."""
        data = {
            'name': 'Coffee',
            'price': '3.50',
            'category': 'invalid_category'
        }
        errors = LlaneroValidator.validate_product_data(data)
        assert 'category' in errors
    
    def test_long_description(self):
        """Test validation with too long description."""
        data = {
            'name': 'Coffee',
            'price': '3.50',
            'description': 'A' * 501  # Too long
        }
        errors = LlaneroValidator.validate_product_data(data)
        assert 'description' in errors


class TestOrderValidation:
    """Test order data validation."""
    
    def test_valid_order_data(self):
        """Test validation of valid order data."""
        data = {
            'customer_id': '1',
            'items': [
                {'product_id': '1', 'quantity': '2'},
                {'product_id': '2', 'quantity': '1'}
            ],
            'payment_method': 'cash'
        }
        errors = LlaneroValidator.validate_order_data(data)
        assert not has_validation_errors(errors)
    
    def test_missing_customer_id(self):
        """Test validation with missing customer ID."""
        data = {
            'items': [{'product_id': '1', 'quantity': '1'}],
            'payment_method': 'cash'
        }
        errors = LlaneroValidator.validate_order_data(data)
        assert 'customer_id' in errors
    
    def test_invalid_customer_id(self):
        """Test validation with invalid customer ID."""
        data = {
            'customer_id': 'invalid',
            'items': [{'product_id': '1', 'quantity': '1'}],
            'payment_method': 'cash'
        }
        errors = LlaneroValidator.validate_order_data(data)
        assert 'customer_id' in errors
    
    def test_empty_items(self):
        """Test validation with empty items list."""
        data = {
            'customer_id': '1',
            'items': [],
            'payment_method': 'cash'
        }
        errors = LlaneroValidator.validate_order_data(data)
        assert 'items' in errors
    
    def test_invalid_item_data(self):
        """Test validation with invalid item data."""
        data = {
            'customer_id': '1',
            'items': [
                {'product_id': 'invalid', 'quantity': '0'}  # Invalid product_id and quantity
            ],
            'payment_method': 'cash'
        }
        errors = LlaneroValidator.validate_order_data(data)
        assert 'item_0' in errors
    
    def test_excessive_quantity(self):
        """Test validation with excessive quantity."""
        data = {
            'customer_id': '1',
            'items': [{'product_id': '1', 'quantity': '101'}],  # Too much
            'payment_method': 'cash'
        }
        errors = LlaneroValidator.validate_order_data(data)
        assert 'item_0' in errors


class TestExpenseValidation:
    """Test expense data validation."""
    
    def test_valid_expense_data(self):
        """Test validation of valid expense data."""
        data = {
            'description': 'Utility bill',
            'amount': '150.00',
            'category': 'utilities',
            'date': date.today().strftime('%Y-%m-%d')
        }
        errors = LlaneroValidator.validate_expense_data(data)
        assert not has_validation_errors(errors)
    
    def test_missing_description(self):
        """Test validation with missing description."""
        data = {
            'amount': '150.00',
            'category': 'utilities',
            'date': date.today().strftime('%Y-%m-%d')
        }
        errors = LlaneroValidator.validate_expense_data(data)
        assert 'description' in errors
    
    def test_short_description(self):
        """Test validation with too short description."""
        data = {
            'description': 'AB',  # Too short
            'amount': '150.00',
            'category': 'utilities',
            'date': date.today().strftime('%Y-%m-%d')
        }
        errors = LlaneroValidator.validate_expense_data(data)
        assert 'description' in errors
    
    def test_future_date(self):
        """Test validation with future date."""
        data = {
            'description': 'Future expense',
            'amount': '150.00',
            'category': 'utilities',
            'date': (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
        }
        errors = LlaneroValidator.validate_expense_data(data)
        assert 'date' in errors
        assert 'Expense date cannot be in the future' in errors['date']
    
    def test_old_date(self):
        """Test validation with very old date."""
        data = {
            'description': 'Old expense',
            'amount': '150.00',
            'category': 'utilities',
            'date': (date.today() - timedelta(days=400)).strftime('%Y-%m-%d')
        }
        errors = LlaneroValidator.validate_expense_data(data)
        assert 'date' in errors


class TestDateRangeValidation:
    """Test date range validation."""
    
    def test_valid_date_range(self):
        """Test validation of valid date range."""
        start_date = '2024-01-01'
        end_date = '2024-01-31'
        errors = LlaneroValidator.validate_date_range(start_date, end_date)
        assert not has_validation_errors(errors)
    
    def test_end_before_start(self):
        """Test validation with end date before start date."""
        start_date = '2024-01-31'
        end_date = '2024-01-01'
        errors = LlaneroValidator.validate_date_range(start_date, end_date)
        assert 'date_range' in errors
    
    def test_future_end_date(self):
        """Test validation with future end date."""
        start_date = '2024-01-01'
        end_date = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
        errors = LlaneroValidator.validate_date_range(start_date, end_date)
        assert 'end_date' in errors
    
    def test_excessive_range(self):
        """Test validation with excessive date range."""
        start_date = '2023-01-01'
        end_date = '2024-12-31'  # More than 1 year
        errors = LlaneroValidator.validate_date_range(start_date, end_date)
        assert 'date_range' in errors


class TestUtilityFunctions:
    """Test utility validation functions."""
    
    def test_validate_required_fields(self):
        """Test required fields validation."""
        data = {'field1': 'value1', 'field2': ''}
        required = ['field1', 'field2', 'field3']
        errors = validate_required_fields(data, required)
        
        assert 'field1' not in errors
        assert 'field2' in errors
        assert 'field3' in errors
    
    def test_has_validation_errors(self):
        """Test error detection."""
        assert has_validation_errors({'field': ['error']}) is True
        assert has_validation_errors({}) is False
        assert has_validation_errors({'field': []}) is False
    
    def test_format_validation_errors(self):
        """Test error formatting."""
        errors = {
            'field1': ['Error 1', 'Error 2'],
            'field2': ['Error 3']
        }
        formatted = format_validation_errors(errors)
        
        assert '• Error 1' in formatted
        assert '• Error 2' in formatted
        assert '• Error 3' in formatted
    
    def test_sanitize_input(self):
        """Test input sanitization."""
        sanitized = LlaneroValidator.sanitize_input('<script>alert("xss")</script>')
        assert '<' not in sanitized
        assert '>' not in sanitized
        assert 'script' in sanitized  # Content remains, just tags removed
    
    def test_validate_pagination(self):
        """Test pagination validation."""
        page, per_page = LlaneroValidator.validate_pagination('2', '50')
        assert page == 2
        assert per_page == 50
        
        page, per_page = LlaneroValidator.validate_pagination('invalid', '150')
        assert page == 1  # Default
        assert per_page == 100  # Max limit
        
        page, per_page = LlaneroValidator.validate_pagination('-1', '-5')
        assert page == 1  # Min limit
        assert per_page == 20  # Default
