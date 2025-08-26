"""
Tests for Llanero Library Management System models.
"""

import pytest
from datetime import datetime, date, timedelta
from decimal import Decimal

from app.models import (
    Customer, Product, Session, Order, OrderItem, 
    Expense, Config, db
)


class TestCustomerModel:
    """Test Customer model functionality."""
    
    def test_create_customer(self, app):
        """Test creating a new customer."""
        with app.app_context():
            # Use a unique mobile number for each test run
            import time
            unique_mobile = f'123456{int(time.time() * 1000) % 10000:04d}'
            
            customer = Customer(
                full_name='Test User',
                mobile_number=unique_mobile,
                email='test@example.com'
            )
            db.session.add(customer)
            db.session.commit()
            
            assert customer.id is not None
            assert customer.full_name == 'Test User'
            assert customer.mobile_number == unique_mobile
            assert customer.subscription_status == 'inactive'  # Default status
            assert customer.created_at is not None
    
    def test_customer_subscription_properties(self, app, sample_customer_with_subscription):
        """Test customer subscription properties."""
        with app.app_context():
            customer = sample_customer_with_subscription
            
            assert customer.has_active_subscription is True
            assert customer.subscription_type == 'monthly'
            assert customer.subscription_rate == Decimal('80.00')
    
    def test_customer_active_session(self, app, sample_customer, active_session):
        """Test customer active session detection."""
        with app.app_context():
            customer = Customer.query.get(sample_customer.id)
            assert customer.has_active_session is True
    
    def test_customer_without_active_session(self, app, sample_customer):
        """Test customer without active session."""
        with app.app_context():
            customer = Customer.query.get(sample_customer.id)
            assert customer.has_active_session is False
    
    def test_customer_string_representation(self, app, sample_customer):
        """Test customer string representation."""
        with app.app_context():
            customer = Customer.query.get(sample_customer.id)
            assert str(customer) == 'John Doe'


class TestProductModel:
    """Test Product model functionality."""
    
    def test_create_product(self, app):
        """Test creating a new product."""
        with app.app_context():
            product = Product(
                name='Test Coffee',
                price=Decimal('4.50'),
                category='beverages',
                description='Delicious test coffee'
            )
            db.session.add(product)
            db.session.commit()
            
            assert product.id is not None
            assert product.name == 'Test Coffee'
            assert product.price == Decimal('4.50')
            assert product.category == 'beverages'
            assert product.is_active is True
    
    def test_product_inventory_relationship(self, app, sample_products):
        """Test product-inventory relationship."""
        with app.app_context():
            product = sample_products[0]
            assert product.inventory is not None
            assert product.inventory.stock_quantity == 50
    
    def test_product_string_representation(self, app, sample_products):
        """Test product string representation."""
        with app.app_context():
            product = sample_products[0]
            assert str(product) == 'Coffee'


class TestSessionModel:
    """Test Session model functionality."""
    
    def test_create_session(self, app, sample_customer):
        """Test creating a new session."""
        with app.app_context():
            session = Session(
                customer_id=sample_customer.id,
                checkin_time=datetime.utcnow(),
                hourly_rate=Decimal('5.00')
            )
            db.session.add(session)
            db.session.commit()
            
            assert session.id is not None
            assert session.customer_id == sample_customer.id
            assert session.hourly_rate == Decimal('5.00')
            assert session.is_active is True
    
    def test_session_duration_calculation(self, app, completed_session):
        """Test session duration calculation."""
        with app.app_context():
            session = Session.query.get(completed_session.id)
            assert session.duration_hours == 2.0
            assert session.total_amount == Decimal('10.00')
    
    def test_active_session_properties(self, app, active_session):
        """Test active session properties."""
        with app.app_context():
            session = Session.query.get(active_session.id)
            assert session.is_active is True
            assert session.checkout_time is None


class TestOrderModel:
    """Test Order model functionality."""
    
    def test_create_order(self, app, sample_customer):
        """Test creating a new order."""
        with app.app_context():
            order = Order(
                customer_id=sample_customer.id,
                total_amount=Decimal('15.99'),
                payment_method='card'
            )
            db.session.add(order)
            db.session.commit()
            
            assert order.id is not None
            assert order.customer_id == sample_customer.id
            assert order.total_amount == Decimal('15.99')
            assert order.payment_method == 'card'
    
    def test_order_items_relationship(self, app, sample_order):
        """Test order-items relationship."""
        with app.app_context():
            order = Order.query.get(sample_order.id)
            assert len(order.items) == 2
            assert sum(item.total_price for item in order.items) == order.total_amount
    
    def test_order_customer_relationship(self, app, sample_order, sample_customer):
        """Test order-customer relationship."""
        with app.app_context():
            order = Order.query.get(sample_order.id)
            assert order.customer.id == sample_customer.id


class TestOrderItemModel:
    """Test OrderItem model functionality."""
    
    def test_create_order_item(self, app, sample_order, sample_products):
        """Test creating an order item."""
        with app.app_context():
            order_item = OrderItem(
                order_id=sample_order.id,
                product_id=sample_products[0].id,
                quantity=2,
                unit_price=sample_products[0].price,
                total_price=sample_products[0].price * 2
            )
            db.session.add(order_item)
            db.session.commit()
            
            assert order_item.id is not None
            assert order_item.quantity == 2
            assert order_item.total_price == sample_products[0].price * 2


class TestExpenseModel:
    """Test Expense model functionality."""
    
    def test_create_expense(self, app):
        """Test creating a new expense."""
        with app.app_context():
            expense = Expense(
                description='Test utility bill',
                amount=Decimal('125.50'),
                category='utilities',
                date=date.today()
            )
            db.session.add(expense)
            db.session.commit()
            
            assert expense.id is not None
            assert expense.description == 'Test utility bill'
            assert expense.amount == Decimal('125.50')
            assert expense.category == 'utilities'
    
    def test_expense_string_representation(self, app, sample_expenses):
        """Test expense string representation."""
        with app.app_context():
            expense = sample_expenses[0]
            assert str(expense) == 'Electricity bill - $150.00'


class TestConfigModel:
    """Test Config model functionality."""
    
    def test_create_config(self, app):
        """Test creating a configuration."""
        with app.app_context():
            config = Config(
                key='test_setting',
                value='test_value',
                description='Test configuration setting'
            )
            db.session.add(config)
            db.session.commit()
            
            assert config.id is not None
            assert config.key == 'test_setting'
            assert config.value == 'test_value'
    
    def test_config_get_value(self, app):
        """Test getting configuration value."""
        with app.app_context():
            # Should have hourly_rate from conftest.py
            hourly_rate = Config.get_value('hourly_rate')
            assert hourly_rate == '5.00'
    
    def test_config_get_decimal_value(self, app):
        """Test getting configuration as decimal."""
        with app.app_context():
            hourly_rate = Config.get_decimal_value('hourly_rate')
            assert hourly_rate == Decimal('5.00')
    
    def test_config_get_nonexistent_value(self, app):
        """Test getting non-existent configuration."""
        with app.app_context():
            value = Config.get_value('nonexistent_key', 'default')
            assert value == 'default'


class TestInventoryModel:
    """Test Inventory model functionality."""
    
    def test_create_inventory(self, app, sample_products):
        """Test creating inventory record."""
        with app.app_context():
            product = sample_products[0]
            inventory = Inventory.query.filter_by(product_id=product.id).first()
            
            assert inventory is not None
            assert inventory.stock_quantity == 50
            assert inventory.min_stock == 10
    
    def test_inventory_low_stock_detection(self, app, sample_products):
        """Test low stock detection."""
        with app.app_context():
            product = sample_products[0]
            inventory = product.inventory
            
            # Set stock below minimum
            inventory.stock_quantity = 5
            db.session.commit()
            
            assert inventory.is_low_stock is True
    
    def test_inventory_expiration_detection(self, app, sample_products):
        """Test expiration detection."""
        with app.app_context():
            product = sample_products[0]
            inventory = product.inventory
            
            # Set expiration date to tomorrow
            inventory.expiration_date = date.today() + timedelta(days=1)
            db.session.commit()
            
            assert inventory.is_expiring_soon is True


class TestModelRelationships:
    """Test model relationships and constraints."""
    
    def test_customer_sessions_relationship(self, app, sample_customer, active_session):
        """Test customer-sessions relationship."""
        with app.app_context():
            customer = Customer.query.get(sample_customer.id)
            assert len(customer.sessions) == 1
            assert customer.sessions[0].id == active_session.id
    
    def test_customer_orders_relationship(self, app, sample_customer, sample_order):
        """Test customer-orders relationship."""
        with app.app_context():
            customer = Customer.query.get(sample_customer.id)
            assert len(customer.orders) == 1
            assert customer.orders[0].id == sample_order.id
    
    def test_product_order_items_relationship(self, app, sample_products, sample_order):
        """Test product-order items relationship."""
        with app.app_context():
            product = sample_products[0]  # Coffee
            # Should have one order item from sample_order
            order_items = OrderItem.query.filter_by(product_id=product.id).all()
            assert len(order_items) == 1
    
    def test_cascade_delete_customer(self, app, sample_customer, active_session, sample_order):
        """Test cascade delete when customer is deleted."""
        with app.app_context():
            customer_id = sample_customer.id
            
            # Delete customer
            db.session.delete(sample_customer)
            db.session.commit()
            
            # Check that related records are also deleted
            sessions = Session.query.filter_by(customer_id=customer_id).all()
            orders = Order.query.filter_by(customer_id=customer_id).all()
            
            assert len(sessions) == 0
            assert len(orders) == 0
