"""
Test configuration and fixtures for Llanero Library Management System tests.
"""

import pytest
import tempfile
import os
from datetime import datetime, date, timedelta
from decimal import Decimal

from app import create_app
from app.models import db, Customer, Product, Session, Order, OrderItem, Expense, Config


@pytest.fixture
def app():
    """Create and configure a test application."""
    # Create a temporary database file
    db_fd, db_path = tempfile.mkstemp()
    
    # Create test configuration class
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = f'sqlite:///{db_path}'
        WTF_CSRF_ENABLED = False
        SECRET_KEY = 'test-secret-key'
        SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    app = create_app()
    app.config.from_object(TestConfig)
    
    with app.app_context():
        db.create_all()
        
        # Create test configuration
        config = Config(
            key='hourly_rate',
            value='5.00',
            description='Hourly rate for library usage'
        )
        db.session.add(config)
        
        config2 = Config(
            key='weekly_subscription_rate',
            value='25.00',
            description='Weekly subscription rate'
        )
        db.session.add(config2)
        
        config3 = Config(
            key='monthly_subscription_rate',
            value='80.00',
            description='Monthly subscription rate'
        )
        db.session.add(config3)
        
        db.session.commit()
    
    yield app
    
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """Create a test client."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Create a test CLI runner."""
    return app.test_cli_runner()


@pytest.fixture
def sample_customer(app):
    """Create a sample customer for testing."""
    with app.app_context():
        customer = Customer(
            full_name='John Doe',
            mobile_number='1234567890',
            email='john@example.com',
            created_at=datetime.utcnow()
        )
        db.session.add(customer)
        db.session.commit()
        return customer


@pytest.fixture
def sample_customer_with_subscription(app):
    """Create a sample customer with active subscription."""
    with app.app_context():
        customer = Customer(
            full_name='Jane Smith',
            mobile_number='0987654321',
            email='jane@example.com',
            subscription_type='monthly',
            subscription_start_date=date.today(),
            subscription_end_date=date.today() + timedelta(days=30),
            subscription_rate=Decimal('80.00'),
            created_at=datetime.utcnow()
        )
        db.session.add(customer)
        db.session.commit()
        return customer


@pytest.fixture
def sample_products(app):
    """Create sample products for testing."""
    with app.app_context():
        products = []
        
        # Coffee
        coffee = Product(
            name='Coffee',
            price=Decimal('3.50'),
            category='beverages',
            description='Fresh brewed coffee',
            is_active=True
        )
        db.session.add(coffee)
        
        # Sandwich
        sandwich = Product(
            name='Sandwich',
            price=Decimal('7.99'),
            category='snacks',
            description='Fresh sandwich',
            is_active=True
        )
        db.session.add(sandwich)
        
        # Notebook
        notebook = Product(
            name='Notebook',
            price=Decimal('5.00'),
            category='other',
            description='Study notebook',
            is_active=True
        )
        db.session.add(notebook)
        
        db.session.commit()
        
        products = [coffee, sandwich, notebook]
        
        # Inventory would be created here if model exists
        
        db.session.commit()
        return products


@pytest.fixture
def active_session(app, sample_customer):
    """Create an active session for testing."""
    with app.app_context():
        session = Session(
            customer_id=sample_customer.id,
            checkin_time=datetime.utcnow() - timedelta(hours=2),
            hourly_rate=Decimal('5.00')
        )
        db.session.add(session)
        db.session.commit()
        return session


@pytest.fixture
def completed_session(app, sample_customer):
    """Create a completed session for testing."""
    with app.app_context():
        checkin = datetime.utcnow() - timedelta(hours=3)
        checkout = datetime.utcnow() - timedelta(hours=1)
        
        session = Session(
            customer_id=sample_customer.id,
            checkin_time=checkin,
            checkout_time=checkout,
            duration_hours=2.0,
            hourly_rate=Decimal('5.00'),
            total_amount=Decimal('10.00')
        )
        db.session.add(session)
        db.session.commit()
        return session


@pytest.fixture
def sample_order(app, sample_customer, sample_products):
    """Create a sample order for testing."""
    with app.app_context():
        order = Order(
            customer_id=sample_customer.id,
            total_amount=Decimal('11.49'),
            payment_method='cash',
            created_at=datetime.utcnow()
        )
        db.session.add(order)
        db.session.flush()  # Get the order ID
        
        # Add order items
        order_items = [
            OrderItem(
                order_id=order.id,
                product_id=sample_products[0].id,  # Coffee
                quantity=1,
                unit_price=sample_products[0].price,
                total_price=sample_products[0].price
            ),
            OrderItem(
                order_id=order.id,
                product_id=sample_products[1].id,  # Sandwich
                quantity=1,
                unit_price=sample_products[1].price,
                total_price=sample_products[1].price
            )
        ]
        
        for item in order_items:
            db.session.add(item)
        
        db.session.commit()
        return order


@pytest.fixture
def sample_expenses(app):
    """Create sample expenses for testing."""
    with app.app_context():
        expenses = []
        
        expense1 = Expense(
            description='Electricity bill',
            amount=Decimal('150.00'),
            category='utilities',
            date=date.today() - timedelta(days=5),
            created_at=datetime.utcnow()
        )
        db.session.add(expense1)
        expenses.append(expense1)
        
        expense2 = Expense(
            description='Coffee supplies',
            amount=Decimal('75.50'),
            category='inventory',
            date=date.today() - timedelta(days=2),
            created_at=datetime.utcnow()
        )
        db.session.add(expense2)
        expenses.append(expense2)
        
        db.session.commit()
        return expenses


@pytest.fixture
def mock_datetime(monkeypatch):
    """Mock datetime for consistent testing."""
    import datetime as dt
    
    class MockDatetime(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2024, 1, 15, 12, 0, 0)
        
        @classmethod
        def utcnow(cls):
            return cls(2024, 1, 15, 12, 0, 0)
    
    monkeypatch.setattr('datetime.datetime', MockDatetime)
    monkeypatch.setattr('app.models.datetime', MockDatetime)


@pytest.fixture
def auth_headers():
    """Basic auth headers for API testing."""
    return {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }


class TestDataFactory:
    """Factory for creating test data."""
    
    @staticmethod
    def create_customer(name="Test Customer", mobile="1111111111", **kwargs):
        """Create a test customer."""
        data = {
            'full_name': name,
            'mobile_number': mobile,
            'email': f"{name.lower().replace(' ', '.')}@test.com",
            **kwargs
        }
        return data
    
    @staticmethod
    def create_product(name="Test Product", price="10.00", **kwargs):
        """Create a test product."""
        data = {
            'name': name,
            'price': price,
            'category': 'other',
            'description': f'{name} for testing',
            **kwargs
        }
        return data
    
    @staticmethod
    def create_order_data(customer_id, items=None, **kwargs):
        """Create test order data."""
        data = {
            'customer_id': customer_id,
            'payment_method': 'cash',
            'items': items or [{'product_id': 1, 'quantity': 1}],
            **kwargs
        }
        return data
    
    @staticmethod
    def create_expense_data(description="Test Expense", amount="50.00", **kwargs):
        """Create test expense data."""
        data = {
            'description': description,
            'amount': amount,
            'category': 'other',
            'date': date.today().strftime('%Y-%m-%d'),
            **kwargs
        }
        return data
