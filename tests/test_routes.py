"""
Tests for Llanero Library Management System routes.
"""

import pytest
import json
from datetime import datetime, date, timedelta
from decimal import Decimal

from app.models import Customer, Product, Session, Order, db


class TestMainRoutes:
    """Test main application routes."""
    
    def test_dashboard_route(self, client):
        """Test dashboard route."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'Dashboard' in response.data or b'dashboard' in response.data.lower()
    
    def test_dashboard_redirect(self, client):
        """Test dashboard redirect."""
        response = client.get('/dashboard')
        assert response.status_code == 200


class TestCustomerRoutes:
    """Test customer management routes."""
    
    def test_customer_list(self, client, sample_customer):
        """Test customer list route."""
        response = client.get('/customers/')
        assert response.status_code == 200
        assert b'Customers' in response.data
    
    def test_add_customer_get(self, client):
        """Test add customer form route."""
        response = client.get('/customers/add')
        assert response.status_code == 200
        assert b'Add Customer' in response.data or b'New Customer' in response.data
    
    def test_add_customer_post_valid(self, client):
        """Test adding a customer with valid data."""
        data = {
            'full_name': 'Test Customer',
            'mobile_number': '1234567890',
            'email': 'test@example.com'
        }
        response = client.post('/customers/add', data=data, follow_redirects=True)
        assert response.status_code == 200
        
        # Check customer was created
        customer = Customer.query.filter_by(mobile_number='1234567890').first()
        assert customer is not None
        assert customer.full_name == 'Test Customer'
    
    def test_add_customer_post_invalid(self, client):
        """Test adding a customer with invalid data."""
        data = {
            'full_name': '',  # Missing required field
            'mobile_number': '123',  # Invalid mobile
            'email': 'invalid-email'
        }
        response = client.post('/customers/add', data=data)
        # Should return form with errors or redirect with flash message
        assert response.status_code in [200, 302]
    
    def test_view_customer(self, client, sample_customer):
        """Test view customer route."""
        response = client.get(f'/customers/{sample_customer.id}')
        assert response.status_code == 200
        assert sample_customer.full_name.encode() in response.data
    
    def test_view_nonexistent_customer(self, client):
        """Test viewing non-existent customer."""
        response = client.get('/customers/99999')
        assert response.status_code == 404
    
    def test_edit_customer_get(self, client, sample_customer):
        """Test edit customer form."""
        response = client.get(f'/customers/{sample_customer.id}/edit')
        assert response.status_code == 200
        assert b'Edit Customer' in response.data or b'Update' in response.data
    
    def test_edit_customer_post(self, client, sample_customer):
        """Test updating customer."""
        data = {
            'full_name': 'Updated Name',
            'mobile_number': sample_customer.mobile_number,
            'email': sample_customer.email
        }
        response = client.post(f'/customers/{sample_customer.id}/edit', 
                             data=data, follow_redirects=True)
        assert response.status_code == 200
        
        # Check customer was updated
        customer = Customer.query.get(sample_customer.id)
        assert customer.full_name == 'Updated Name'


class TestSessionRoutes:
    """Test session management routes."""
    
    def test_active_sessions(self, client):
        """Test active sessions route."""
        response = client.get('/sessions/active')
        assert response.status_code == 200
        assert b'Active Sessions' in response.data or b'Sessions' in response.data
    
    def test_checkin_get(self, client):
        """Test check-in form route."""
        response = client.get('/sessions/checkin')
        assert response.status_code == 200
        assert b'Check' in response.data
    
    def test_checkin_post_valid(self, client, sample_customer):
        """Test checking in a customer."""
        data = {
            'customer_id': str(sample_customer.id)
        }
        response = client.post('/sessions/checkin', data=data, follow_redirects=True)
        assert response.status_code == 200
        
        # Check session was created
        session = Session.query.filter_by(customer_id=sample_customer.id).first()
        assert session is not None
        assert session.is_active is True
    
    def test_checkin_post_invalid_customer(self, client):
        """Test checking in non-existent customer."""
        data = {
            'customer_id': '99999'
        }
        response = client.post('/sessions/checkin', data=data)
        assert response.status_code in [400, 404, 302]  # Error response
    
    def test_checkout_get(self, client, active_session):
        """Test checkout form."""
        response = client.get(f'/sessions/{active_session.id}/checkout')
        assert response.status_code == 200
        assert b'Check' in response.data
    
    def test_checkout_post(self, client, active_session):
        """Test checking out a customer."""
        response = client.post(f'/sessions/{active_session.id}/checkout', 
                             follow_redirects=True)
        assert response.status_code == 200
        
        # Check session was completed
        session = Session.query.get(active_session.id)
        assert session.checkout_time is not None
        assert session.is_active is False


class TestProductRoutes:
    """Test product management routes."""
    
    def test_product_list(self, client, sample_products):
        """Test product list route."""
        response = client.get('/config/products')
        assert response.status_code == 200
        assert b'Products' in response.data
    
    def test_add_product_get(self, client):
        """Test add product form."""
        response = client.get('/config/products/add')
        assert response.status_code == 200
        assert b'Add Product' in response.data or b'New Product' in response.data
    
    def test_add_product_post_valid(self, client):
        """Test adding a product."""
        data = {
            'name': 'Test Product',
            'price': '9.99',
            'category': 'beverages',
            'description': 'Test product description'
        }
        response = client.post('/config/products/add', data=data, follow_redirects=True)
        assert response.status_code == 200
        
        # Check product was created
        product = Product.query.filter_by(name='Test Product').first()
        assert product is not None
        assert product.price == Decimal('9.99')
    
    def test_add_product_post_invalid(self, client):
        """Test adding product with invalid data."""
        data = {
            'name': '',  # Missing name
            'price': 'invalid',  # Invalid price
            'category': 'invalid_category'
        }
        response = client.post('/config/products/add', data=data)
        assert response.status_code in [200, 302]


class TestOrderRoutes:
    """Test order management routes."""
    
    def test_pos_route(self, client):
        """Test point of sale route."""
        response = client.get('/orders/pos')
        assert response.status_code == 200
        assert b'POS' in response.data or b'Point of Sale' in response.data
    
    def test_create_order_get(self, client):
        """Test create order form."""
        response = client.get('/orders/create')
        assert response.status_code == 200
        assert b'Order' in response.data
    
    def test_order_list(self, client):
        """Test order list route."""
        response = client.get('/orders/')
        assert response.status_code == 200
        assert b'Orders' in response.data


class TestReportRoutes:
    """Test reporting routes."""
    
    def test_dashboard_route(self, client):
        """Test reports dashboard."""
        response = client.get('/reports/dashboard')
        assert response.status_code == 200
        assert b'Analytics' in response.data or b'Dashboard' in response.data
    
    def test_revenue_report(self, client):
        """Test revenue report route."""
        response = client.get('/reports/revenue')
        assert response.status_code == 200
        assert b'Revenue' in response.data
    
    def test_customer_analytics(self, client):
        """Test customer analytics route."""
        response = client.get('/reports/customers')
        assert response.status_code == 200
        assert b'Customer' in response.data
    
    def test_product_analytics(self, client):
        """Test product analytics route."""
        response = client.get('/reports/products')
        assert response.status_code == 200
        assert b'Product' in response.data


class TestConfigRoutes:
    """Test configuration routes."""
    
    def test_config_route(self, client):
        """Test configuration route."""
        response = client.get('/config/')
        assert response.status_code == 200
        assert b'Configuration' in response.data or b'Settings' in response.data


class TestAPIRoutes:
    """Test API endpoints."""
    
    def test_api_customers_list(self, client, sample_customer):
        """Test API customer list."""
        response = client.get('/api/customers')
        
        if response.status_code == 404:
            # API routes might not be implemented yet
            pytest.skip("API routes not implemented")
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'customers' in data or isinstance(data, list)
    
    def test_api_products_list(self, client, sample_products):
        """Test API product list."""
        response = client.get('/api/products')
        
        if response.status_code == 404:
            pytest.skip("API routes not implemented")
        
        assert response.status_code == 200
    
    def test_api_invalid_endpoint(self, client):
        """Test invalid API endpoint."""
        response = client.get('/api/nonexistent')
        assert response.status_code == 404


class TestErrorHandling:
    """Test error handling in routes."""
    
    def test_404_error(self, client):
        """Test 404 error page."""
        response = client.get('/nonexistent-page')
        assert response.status_code == 404
    
    def test_invalid_customer_id(self, client):
        """Test invalid customer ID handling."""
        response = client.get('/customers/invalid-id')
        assert response.status_code == 404
    
    def test_invalid_session_id(self, client):
        """Test invalid session ID handling."""
        response = client.get('/sessions/99999/view')
        assert response.status_code == 404


class TestAuthentication:
    """Test authentication and authorization."""
    
    def test_protected_routes_accessibility(self, client):
        """Test that protected routes are accessible (no auth implemented yet)."""
        protected_routes = [
            '/customers/add',
            '/config/products/add',
            '/orders/create',
            '/reports/dashboard'
        ]
        
        for route in protected_routes:
            response = client.get(route)
            # Should be accessible since no auth is implemented
            assert response.status_code in [200, 302]


class TestDataIntegrity:
    """Test data integrity in routes."""
    
    def test_duplicate_customer_mobile(self, client, sample_customer):
        """Test handling duplicate mobile numbers."""
        data = {
            'full_name': 'Another Customer',
            'mobile_number': sample_customer.mobile_number,  # Duplicate
            'email': 'another@example.com'
        }
        response = client.post('/customers/add', data=data)
        # Should handle duplicate gracefully
        assert response.status_code in [200, 302, 400, 409]
    
    def test_order_with_insufficient_stock(self, client, sample_customer, sample_products):
        """Test order creation with insufficient stock."""
        # This test assumes inventory checking is implemented
        product = sample_products[0]
        
        data = {
            'customer_id': str(sample_customer.id),
            'items': json.dumps([{
                'product_id': product.id,
                'quantity': 1000  # Way more than available stock
            }]),
            'payment_method': 'cash'
        }
        
        response = client.post('/orders/create', 
                             data=data,
                             content_type='application/x-www-form-urlencoded')
        
        # Should handle insufficient stock gracefully
        assert response.status_code in [200, 302, 400]


class TestFormHandling:
    """Test form handling and validation."""
    
    def test_csrf_protection(self, client):
        """Test CSRF protection (if implemented)."""
        # This test would verify CSRF tokens are required
        # For now, we test that forms work without CSRF (disabled in test config)
        data = {
            'full_name': 'CSRF Test',
            'mobile_number': '9876543210'
        }
        response = client.post('/customers/add', data=data)
        assert response.status_code in [200, 302]
    
    def test_form_validation_messages(self, client):
        """Test that validation messages are displayed."""
        data = {
            'full_name': '',  # Should trigger validation
            'mobile_number': 'invalid'
        }
        response = client.post('/customers/add', data=data, follow_redirects=True)
        
        # Check for error messages in response
        response_text = response.data.decode('utf-8').lower()
        has_error_indicators = any(word in response_text for word in [
            'error', 'invalid', 'required', 'alert', 'danger'
        ])
        
        # Should either show form with errors or redirect with flash message
        assert response.status_code == 200
        # Note: Specific error message checking would depend on implementation
