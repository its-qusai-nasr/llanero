"""
Comprehensive validation utilities for the Llanero Library Management System.
Provides robust validation for all user inputs and business logic.
"""

import re
from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional, Union, Tuple


class ValidationError(Exception):
    """Custom exception for validation errors."""
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(message)


class LlaneroValidator:
    """Main validation class for all Llanero system validations."""
    
    @staticmethod
    def validate_customer_data(data: Dict) -> Dict[str, List[str]]:
        """Validate customer registration/update data."""
        errors = {}
        
        # Full name validation
        full_name = data.get('full_name', '').strip()
        if not full_name:
            errors['full_name'] = ['Full name is required']
        elif len(full_name) < 2:
            errors['full_name'] = ['Full name must be at least 2 characters']
        elif len(full_name) > 100:
            errors['full_name'] = ['Full name cannot exceed 100 characters']
        elif not re.match(r'^[a-zA-Z\s\-\'\.]+$', full_name):
            errors['full_name'] = ['Full name can only contain letters, spaces, hyphens, apostrophes, and periods']
        
        # Mobile number validation
        mobile = data.get('mobile_number', '').strip()
        if not mobile:
            errors['mobile_number'] = ['Mobile number is required']
        else:
            # Remove common formatting characters
            clean_mobile = re.sub(r'[\s\-\(\)\+]', '', mobile)
            if not re.match(r'^\d{10,15}$', clean_mobile):
                errors['mobile_number'] = ['Mobile number must be 10-15 digits']
        
        # Email validation (optional)
        email = data.get('email', '').strip()
        if email:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, email):
                errors['email'] = ['Please enter a valid email address']
        
        return errors
    
    @staticmethod
    def validate_subscription_data(data: Dict) -> Dict[str, List[str]]:
        """Validate subscription creation/update data."""
        errors = {}
        
        # Subscription type validation
        subscription_type = data.get('subscription_type')
        valid_types = ['weekly', 'monthly']
        if not subscription_type:
            errors['subscription_type'] = ['Subscription type is required']
        elif subscription_type not in valid_types:
            errors['subscription_type'] = [f'Subscription type must be one of: {", ".join(valid_types)}']
        
        # Start date validation
        start_date_str = data.get('start_date')
        if not start_date_str:
            errors['start_date'] = ['Start date is required']
        else:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                if start_date < date.today():
                    errors['start_date'] = ['Start date cannot be in the past']
            except ValueError:
                errors['start_date'] = ['Invalid date format. Use YYYY-MM-DD']
        
        # Rate validation
        rate = data.get('rate')
        if rate is not None:
            try:
                rate_decimal = Decimal(str(rate))
                if rate_decimal <= 0:
                    errors['rate'] = ['Rate must be greater than 0']
                elif rate_decimal > Decimal('9999.99'):
                    errors['rate'] = ['Rate cannot exceed $9999.99']
            except (InvalidOperation, ValueError):
                errors['rate'] = ['Invalid rate format']
        
        return errors
    
    @staticmethod
    def validate_product_data(data: Dict) -> Dict[str, List[str]]:
        """Validate product creation/update data."""
        errors = {}
        
        # Product name validation
        name = data.get('name', '').strip()
        if not name:
            errors['name'] = ['Product name is required']
        elif len(name) < 2:
            errors['name'] = ['Product name must be at least 2 characters']
        elif len(name) > 100:
            errors['name'] = ['Product name cannot exceed 100 characters']
        
        # Price validation
        price = data.get('price')
        if price is None or price == '':
            errors['price'] = ['Price is required']
        else:
            try:
                price_decimal = Decimal(str(price))
                if price_decimal < 0:
                    errors['price'] = ['Price cannot be negative']
                elif price_decimal > Decimal('999.99'):
                    errors['price'] = ['Price cannot exceed $999.99']
            except (InvalidOperation, ValueError):
                errors['price'] = ['Invalid price format']
        
        # Category validation
        category = data.get('category', '').strip()
        valid_categories = ['beverages', 'snacks', 'other']
        if category and category not in valid_categories:
            errors['category'] = [f'Category must be one of: {", ".join(valid_categories)}']
        
        # Description validation (optional)
        description = data.get('description', '').strip()
        if description and len(description) > 500:
            errors['description'] = ['Description cannot exceed 500 characters']
        
        return errors
    
    @staticmethod
    def validate_inventory_data(data: Dict) -> Dict[str, List[str]]:
        """Validate inventory update data."""
        errors = {}
        
        # Stock quantity validation
        stock_quantity = data.get('stock_quantity')
        if stock_quantity is not None:
            try:
                stock_int = int(stock_quantity)
                if stock_int < 0:
                    errors['stock_quantity'] = ['Stock quantity cannot be negative']
                elif stock_int > 10000:
                    errors['stock_quantity'] = ['Stock quantity cannot exceed 10,000']
            except (ValueError, TypeError):
                errors['stock_quantity'] = ['Stock quantity must be a valid number']
        
        # Minimum stock validation
        min_stock = data.get('min_stock')
        if min_stock is not None:
            try:
                min_stock_int = int(min_stock)
                if min_stock_int < 0:
                    errors['min_stock'] = ['Minimum stock cannot be negative']
                elif min_stock_int > 1000:
                    errors['min_stock'] = ['Minimum stock cannot exceed 1,000']
            except (ValueError, TypeError):
                errors['min_stock'] = ['Minimum stock must be a valid number']
        
        # Expiration date validation (optional)
        expiration_date_str = data.get('expiration_date')
        if expiration_date_str:
            try:
                expiration_date = datetime.strptime(expiration_date_str, '%Y-%m-%d').date()
                if expiration_date <= date.today():
                    errors['expiration_date'] = ['Expiration date must be in the future']
            except ValueError:
                errors['expiration_date'] = ['Invalid date format. Use YYYY-MM-DD']
        
        return errors
    
    @staticmethod
    def validate_order_data(data: Dict) -> Dict[str, List[str]]:
        """Validate order creation data."""
        errors = {}
        
        # Customer ID validation
        customer_id = data.get('customer_id')
        if not customer_id:
            errors['customer_id'] = ['Customer is required']
        else:
            try:
                customer_id_int = int(customer_id)
                if customer_id_int <= 0:
                    errors['customer_id'] = ['Invalid customer ID']
            except (ValueError, TypeError):
                errors['customer_id'] = ['Invalid customer ID format']
        
        # Order items validation
        items = data.get('items', [])
        if not items:
            errors['items'] = ['At least one item is required']
        else:
            for i, item in enumerate(items):
                item_errors = []
                
                # Product ID validation
                product_id = item.get('product_id')
                if not product_id:
                    item_errors.append('Product is required')
                else:
                    try:
                        product_id_int = int(product_id)
                        if product_id_int <= 0:
                            item_errors.append('Invalid product ID')
                    except (ValueError, TypeError):
                        item_errors.append('Invalid product ID format')
                
                # Quantity validation
                quantity = item.get('quantity')
                if not quantity:
                    item_errors.append('Quantity is required')
                else:
                    try:
                        quantity_int = int(quantity)
                        if quantity_int <= 0:
                            item_errors.append('Quantity must be greater than 0')
                        elif quantity_int > 100:
                            item_errors.append('Quantity cannot exceed 100')
                    except (ValueError, TypeError):
                        item_errors.append('Invalid quantity format')
                
                if item_errors:
                    errors[f'item_{i}'] = item_errors
        
        # Payment method validation
        payment_method = data.get('payment_method')
        valid_methods = ['cash', 'card', 'transfer']
        if payment_method and payment_method not in valid_methods:
            errors['payment_method'] = [f'Payment method must be one of: {", ".join(valid_methods)}']
        
        return errors
    
    @staticmethod
    def validate_expense_data(data: Dict) -> Dict[str, List[str]]:
        """Validate expense creation/update data."""
        errors = {}
        
        # Description validation
        description = data.get('description', '').strip()
        if not description:
            errors['description'] = ['Description is required']
        elif len(description) < 3:
            errors['description'] = ['Description must be at least 3 characters']
        elif len(description) > 200:
            errors['description'] = ['Description cannot exceed 200 characters']
        
        # Amount validation
        amount = data.get('amount')
        if amount is None or amount == '':
            errors['amount'] = ['Amount is required']
        else:
            try:
                amount_decimal = Decimal(str(amount))
                if amount_decimal <= 0:
                    errors['amount'] = ['Amount must be greater than 0']
                elif amount_decimal > Decimal('99999.99'):
                    errors['amount'] = ['Amount cannot exceed $99,999.99']
            except (InvalidOperation, ValueError):
                errors['amount'] = ['Invalid amount format']
        
        # Category validation
        category = data.get('category')
        valid_categories = ['utilities', 'inventory', 'maintenance', 'marketing', 'other']
        if not category:
            errors['category'] = ['Category is required']
        elif category not in valid_categories:
            errors['category'] = [f'Category must be one of: {", ".join(valid_categories)}']
        
        # Date validation
        expense_date_str = data.get('date')
        if not expense_date_str:
            errors['date'] = ['Date is required']
        else:
            try:
                expense_date = datetime.strptime(expense_date_str, '%Y-%m-%d').date()
                if expense_date > date.today():
                    errors['date'] = ['Expense date cannot be in the future']
                elif expense_date < date.today() - timedelta(days=365):
                    errors['date'] = ['Expense date cannot be more than 1 year ago']
            except ValueError:
                errors['date'] = ['Invalid date format. Use YYYY-MM-DD']
        
        return errors
    
    @staticmethod
    def validate_session_data(data: Dict) -> Dict[str, List[str]]:
        """Validate session check-in/check-out data."""
        errors = {}
        
        # Customer ID validation
        customer_id = data.get('customer_id')
        if not customer_id:
            errors['customer_id'] = ['Customer is required']
        else:
            try:
                customer_id_int = int(customer_id)
                if customer_id_int <= 0:
                    errors['customer_id'] = ['Invalid customer ID']
            except (ValueError, TypeError):
                errors['customer_id'] = ['Invalid customer ID format']
        
        # Check-in time validation (for manual entries)
        checkin_time_str = data.get('checkin_time')
        if checkin_time_str:
            try:
                checkin_time = datetime.strptime(checkin_time_str, '%Y-%m-%d %H:%M')
                if checkin_time > datetime.now():
                    errors['checkin_time'] = ['Check-in time cannot be in the future']
                elif checkin_time < datetime.now() - timedelta(days=7):
                    errors['checkin_time'] = ['Check-in time cannot be more than 7 days ago']
            except ValueError:
                errors['checkin_time'] = ['Invalid date/time format. Use YYYY-MM-DD HH:MM']
        
        # Check-out time validation
        checkout_time_str = data.get('checkout_time')
        if checkout_time_str:
            try:
                checkout_time = datetime.strptime(checkout_time_str, '%Y-%m-%d %H:%M')
                if checkout_time > datetime.now():
                    errors['checkout_time'] = ['Check-out time cannot be in the future']
                
                # Validate check-out is after check-in
                if checkin_time_str:
                    checkin_time = datetime.strptime(checkin_time_str, '%Y-%m-%d %H:%M')
                    if checkout_time <= checkin_time:
                        errors['checkout_time'] = ['Check-out time must be after check-in time']
                    
                    # Validate session duration (max 24 hours)
                    duration = checkout_time - checkin_time
                    if duration.total_seconds() > 24 * 3600:
                        errors['checkout_time'] = ['Session duration cannot exceed 24 hours']
                        
            except ValueError:
                errors['checkout_time'] = ['Invalid date/time format. Use YYYY-MM-DD HH:MM']
        
        return errors
    
    @staticmethod
    def validate_config_data(data: Dict) -> Dict[str, List[str]]:
        """Validate configuration update data."""
        errors = {}
        
        # Hourly rate validation
        hourly_rate = data.get('hourly_rate')
        if hourly_rate is not None:
            try:
                rate_decimal = Decimal(str(hourly_rate))
                if rate_decimal <= 0:
                    errors['hourly_rate'] = ['Hourly rate must be greater than 0']
                elif rate_decimal > Decimal('999.99'):
                    errors['hourly_rate'] = ['Hourly rate cannot exceed $999.99']
            except (InvalidOperation, ValueError):
                errors['hourly_rate'] = ['Invalid hourly rate format']
        
        # Weekly subscription rate validation
        weekly_rate = data.get('weekly_subscription_rate')
        if weekly_rate is not None:
            try:
                rate_decimal = Decimal(str(weekly_rate))
                if rate_decimal <= 0:
                    errors['weekly_subscription_rate'] = ['Weekly rate must be greater than 0']
                elif rate_decimal > Decimal('9999.99'):
                    errors['weekly_subscription_rate'] = ['Weekly rate cannot exceed $9999.99']
            except (InvalidOperation, ValueError):
                errors['weekly_subscription_rate'] = ['Invalid weekly rate format']
        
        # Monthly subscription rate validation
        monthly_rate = data.get('monthly_subscription_rate')
        if monthly_rate is not None:
            try:
                rate_decimal = Decimal(str(monthly_rate))
                if rate_decimal <= 0:
                    errors['monthly_subscription_rate'] = ['Monthly rate must be greater than 0']
                elif rate_decimal > Decimal('9999.99'):
                    errors['monthly_subscription_rate'] = ['Monthly rate cannot exceed $9999.99']
            except (InvalidOperation, ValueError):
                errors['monthly_subscription_rate'] = ['Invalid monthly rate format']
        
        # Library name validation
        library_name = data.get('library_name', '').strip()
        if library_name:
            if len(library_name) < 2:
                errors['library_name'] = ['Library name must be at least 2 characters']
            elif len(library_name) > 100:
                errors['library_name'] = ['Library name cannot exceed 100 characters']
        
        return errors
    
    @staticmethod
    def validate_date_range(start_date_str: str, end_date_str: str) -> Dict[str, List[str]]:
        """Validate date range for reports."""
        errors = {}
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            
            if start_date > end_date:
                errors['date_range'] = ['Start date must be before end date']
            
            if end_date > date.today():
                errors['end_date'] = ['End date cannot be in the future']
            
            # Validate date range is not too large (max 1 year)
            if (end_date - start_date).days > 365:
                errors['date_range'] = ['Date range cannot exceed 1 year']
                
        except ValueError:
            errors['date_format'] = ['Invalid date format. Use YYYY-MM-DD']
        
        return errors
    
    @staticmethod
    def sanitize_input(value: str) -> str:
        """Sanitize string input to prevent XSS and other attacks."""
        if not isinstance(value, str):
            return str(value)
        
        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>"\']', '', value)
        # Limit length
        sanitized = sanitized[:1000]
        # Strip whitespace
        return sanitized.strip()
    
    @staticmethod
    def validate_pagination(page: Union[str, int], per_page: Union[str, int] = None) -> Tuple[int, int]:
        """Validate and normalize pagination parameters."""
        try:
            page_int = int(page) if page else 1
            if page_int < 1:
                page_int = 1
        except (ValueError, TypeError):
            page_int = 1
        
        try:
            per_page_int = int(per_page) if per_page else 20
            if per_page_int < 1:
                per_page_int = 20
            elif per_page_int > 100:
                per_page_int = 100
        except (ValueError, TypeError):
            per_page_int = 20
        
        return page_int, per_page_int


def validate_required_fields(data: Dict, required_fields: List[str]) -> Dict[str, List[str]]:
    """Generic validation for required fields."""
    errors = {}
    for field in required_fields:
        if field not in data or not data[field] or (isinstance(data[field], str) and not data[field].strip()):
            errors[field] = [f'{field.replace("_", " ").title()} is required']
    return errors


def has_validation_errors(errors: Dict[str, List[str]]) -> bool:
    """Check if validation errors exist."""
    return bool(errors and any(errors.values()))


def format_validation_errors(errors: Dict[str, List[str]]) -> str:
    """Format validation errors for display."""
    if not errors:
        return ""
    
    formatted_errors = []
    for field, field_errors in errors.items():
        for error in field_errors:
            formatted_errors.append(f"• {error}")
    
    return "\n".join(formatted_errors)
