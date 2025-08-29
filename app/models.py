"""
Llanero Library Management App Models
SQLAlchemy models corresponding to database schema
"""
from datetime import datetime, date
from decimal import Decimal
from app import db
from sqlalchemy import func

class Config(db.Model):
    """Configuration settings for the application"""
    __tablename__ = 'config'
    
    id = db.Column(db.Integer, primary_key=True)
    key_name = db.Column(db.String(50), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    def get_value(cls, key_name, default=None):
        """Get configuration value by key"""
        config_item = cls.query.filter_by(key_name=key_name).first()
        return config_item.value if config_item else default
    
    @classmethod
    def set_value(cls, key_name, value, description=None):
        """Set configuration value"""
        config_item = cls.query.filter_by(key_name=key_name).first()
        if config_item:
            config_item.value = value
            config_item.updated_at = datetime.utcnow()
            if description:
                config_item.description = description
        else:
            config_item = cls(key_name=key_name, value=value, description=description)
            db.session.add(config_item)
        db.session.commit()
        return config_item

class Customer(db.Model):
    """Customer/Client model"""
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    mobile_number = db.Column(db.String(20), unique=True, nullable=True)
    email = db.Column(db.String(100))
    subscription_type = db.Column(db.String(20), default='none')  # none, weekly, monthly
    subscription_start_date = db.Column(db.Date)
    subscription_end_date = db.Column(db.Date)
    subscription_status = db.Column(db.String(20), default='inactive')  # active, inactive, expired
    total_spent = db.Column(db.Numeric(10, 2), default=0.00)
    total_hours = db.Column(db.Numeric(8, 2), default=0.00)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    sessions = db.relationship('Session', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    orders = db.relationship('Order', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    subscription_payments = db.relationship('SubscriptionPayment', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Customer {self.full_name}>'
    
    @property
    def has_active_subscription(self):
        """Check if customer has an active subscription"""
        return (self.subscription_status == 'active' and 
                self.subscription_end_date and 
                self.subscription_end_date >= date.today())
    
    @property
    def current_session(self):
        """Get current active session if any"""
        return self.sessions.filter_by(status='active').first()
    
    def get_monthly_spending(self, year, month):
        """Get total spending for a specific month"""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)
        
        total = db.session.query(func.sum(Order.total_amount)).filter(
            Order.customer_id == self.id,
            Order.created_at >= start_date,
            Order.created_at < end_date
        ).scalar()
        
        return Decimal(str(total or 0))

class Session(db.Model):
    """Customer session (check-in/check-out) model"""
    __tablename__ = 'sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    check_in_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    check_out_time = db.Column(db.DateTime)
    total_hours = db.Column(db.Numeric(8, 2))
    hourly_rate = db.Column(db.Numeric(8, 2))
    time_charge = db.Column(db.Numeric(10, 2), default=0.00)
    subscription_active = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled
    
    # Unified payment fields
    total_amount = db.Column(db.Numeric(10, 2), default=0.00)  # time_charge + orders_total
    discount_amount = db.Column(db.Numeric(10, 2), default=0.00)  # discount applied to total
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, refunded  
    payment_method = db.Column(db.String(20), default='cash')  # cash, card, digital, account
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('SessionItem', backref='session', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Session {self.id} - {self.customer.full_name}>'
    
    @property
    def duration_hours(self):
        """Calculate current duration in hours"""
        end_time = self.check_out_time or datetime.utcnow()
        duration = end_time - self.check_in_time
        return round(duration.total_seconds() / 3600, 2)
    
    def calculate_charges(self):
        """Calculate time charges based on current settings"""
        if self.subscription_active:
            return 0.00
        
        hours = Decimal(str(self.duration_hours))
        rate = Decimal(str(self.hourly_rate or Config.get_value('hourly_rate', '5.00')))
        return round(hours * rate, 2)
    
    @property
    def items_total(self):
        """Calculate total cost of all items in this session"""
        return sum(item.total_price for item in self.items)
    
    @property
    def items_count(self):
        """Total number of items in session"""
        return sum(item.quantity for item in self.items)

class SessionItem(db.Model):
    """Individual items purchased during a session"""
    __tablename__ = 'session_items'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Numeric(8, 2), nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<SessionItem {self.product.name} x {self.quantity}>'

class Category(db.Model):
    """Product categories"""
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    products = db.relationship('Product', backref='category', lazy='dynamic')
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Product(db.Model):
    """Products/Items for sale"""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    price = db.Column(db.Numeric(8, 2), nullable=False)
    cost_price = db.Column(db.Numeric(8, 2), default=0.00)
    current_stock = db.Column(db.Integer, default=0)
    min_stock_alert = db.Column(db.Integer, default=5)
    expiry_date = db.Column(db.Date)
    expiry_alert_days = db.Column(db.Integer, default=7)
    is_active = db.Column(db.Boolean, default=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='product', lazy='dynamic')
    session_items = db.relationship('SessionItem', backref='product', lazy='dynamic')
    stock_movements = db.relationship('StockMovement', backref='product', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Product {self.name}>'
    
    @property
    def is_low_stock(self):
        """Check if product is low on stock"""
        return self.current_stock <= self.min_stock_alert
    
    @property
    def days_until_expiry(self):
        """Days until expiry (negative if expired)"""
        if not self.expiry_date:
            return None
        delta = self.expiry_date - date.today()
        return delta.days
    
    @property
    def is_expiring_soon(self):
        """Check if product is expiring soon"""
        days = self.days_until_expiry
        return days is not None and 0 <= days <= self.expiry_alert_days

class Order(db.Model):
    """Customer orders/purchases"""
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'))
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    tax_amount = db.Column(db.Numeric(10, 2), default=0.00)
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, refunded
    payment_method = db.Column(db.String(20), default='cash')  # cash, card, digital, account
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('OrderItem', backref='order', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Order {self.id} - {self.customer.full_name}>'
    
    @property
    def items_count(self):
        """Total number of items in order"""
        return sum(item.quantity for item in self.items)

class OrderItem(db.Model):
    """Individual items in an order"""
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Numeric(8, 2), nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<OrderItem {self.product.name} x {self.quantity}>'

class Expense(db.Model):
    """Business expenses"""
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    expense_date = db.Column(db.Date, nullable=False, default=date.today)
    category = db.Column(db.String(50))
    reason = db.Column(db.Text, nullable=False)
    receipt_reference = db.Column(db.String(100))
    vendor = db.Column(db.String(100))
    payment_method = db.Column(db.String(20), default='cash')
    is_recurring = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Expense {self.amount} - {self.reason}>'

class StockMovement(db.Model):
    """Inventory stock movements"""
    __tablename__ = 'stock_movements'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    movement_type = db.Column(db.String(20), nullable=False)  # in, out, adjustment, expired
    quantity = db.Column(db.Integer, nullable=False)
    previous_stock = db.Column(db.Integer, nullable=False)
    new_stock = db.Column(db.Integer, nullable=False)
    reference_id = db.Column(db.Integer)  # Order ID or other reference
    reference_type = db.Column(db.String(20))  # order, manual, expired, etc.
    reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<StockMovement {self.product.name} {self.movement_type} {self.quantity}>'

class SubscriptionPayment(db.Model):
    """Subscription payments tracking"""
    __tablename__ = 'subscription_payments'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    subscription_type = db.Column(db.String(20), nullable=False)  # weekly, monthly
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    payment_status = db.Column(db.String(20), default='paid')  # paid, pending, failed, refunded
    payment_method = db.Column(db.String(20), default='cash')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<SubscriptionPayment {self.customer.full_name} {self.subscription_type}>'
