#!/usr/bin/env python3
"""
Llanero Library Management App
Main application entry point
"""
import os
from flask.cli import with_appcontext
import click
from app import create_app, db
from app.models import *

# Create Flask application
app = create_app(os.getenv('FLASK_ENV') or 'default')

@app.shell_context_processor
def make_shell_context():
    """Make database models available in Flask shell"""
    return {
        'db': db,
        'Config': Config,
        'Customer': Customer,
        'Session': Session,
        'Category': Category,
        'Product': Product,
        'Order': Order,
        'OrderItem': OrderItem,
        'Expense': Expense,
        'StockMovement': StockMovement,
        'SubscriptionPayment': SubscriptionPayment
    }

@app.cli.command()
@with_appcontext
def init_db():
    """Initialize the database with schema and default data."""
    db.create_all()
    
    # Add default configuration
    default_configs = [
        ('hourly_rate', '5.00', 'Rate per hour in local currency'),
        ('weekly_subscription_price', '25.00', 'Weekly subscription price'),
        ('monthly_subscription_price', '90.00', 'Monthly subscription price'),
        ('currency_symbol', '$', 'Currency symbol for display'),
        ('library_name', 'Llanero Library', 'Name of the library'),
        ('tax_rate', '0.00', 'Tax rate as decimal (0.15 = 15%)')
    ]
    
    for key, value, description in default_configs:
        if not Config.query.filter_by(key_name=key).first():
            config_item = Config(key_name=key, value=value, description=description)
            db.session.add(config_item)
    
    # Add default categories
    default_categories = [
        ('Beverages', 'Drinks and beverages'),
        ('Snacks', 'Food items and snacks'),
        ('Supplies', 'Library supplies and materials'),
        ('Services', 'Additional services')
    ]
    
    for name, description in default_categories:
        if not Category.query.filter_by(name=name).first():
            category = Category(name=name, description=description)
            db.session.add(category)
    
    db.session.commit()
    click.echo('Database initialized with default data.')

@app.cli.command()
@with_appcontext
def reset_db():
    """Reset the database (WARNING: This will delete all data!)"""
    if click.confirm('This will delete all data. Are you sure?'):
        db.drop_all()
        db.create_all()
        
        # Re-run init_db logic
        ctx = app.make_shell_context()
        ctx['init_db']()
        
        click.echo('Database reset successfully.')

@app.cli.command()
@with_appcontext
def sample_data():
    """Add sample data for testing"""
    # Add sample customers
    customers_data = [
        {'full_name': 'Ahmed Hassan', 'mobile_number': '+1234567890', 'email': 'ahmed@example.com'},
        {'full_name': 'Sarah Wilson', 'mobile_number': '+1234567891', 'email': 'sarah@example.com', 
         'subscription_type': 'monthly', 'subscription_status': 'active'},
        {'full_name': 'Carlos Rodriguez', 'mobile_number': '+1234567892', 'email': 'carlos@example.com',
         'subscription_type': 'weekly', 'subscription_status': 'active'}
    ]
    
    for data in customers_data:
        if not Customer.query.filter_by(mobile_number=data['mobile_number']).first():
            customer = Customer(**data)
            db.session.add(customer)
    
    # Add sample products
    beverages_cat = Category.query.filter_by(name='Beverages').first()
    snacks_cat = Category.query.filter_by(name='Snacks').first()
    
    products_data = [
        {'name': 'Coffee', 'category_id': beverages_cat.id, 'price': 2.50, 'current_stock': 50},
        {'name': 'Tea', 'category_id': beverages_cat.id, 'price': 2.00, 'current_stock': 30},
        {'name': 'Water Bottle', 'category_id': beverages_cat.id, 'price': 1.50, 'current_stock': 25},
        {'name': 'Sandwich', 'category_id': snacks_cat.id, 'price': 4.00, 'current_stock': 15},
        {'name': 'Cookies', 'category_id': snacks_cat.id, 'price': 1.50, 'current_stock': 20},
        {'name': 'Chips', 'category_id': snacks_cat.id, 'price': 2.00, 'current_stock': 10}
    ]
    
    for data in products_data:
        if not Product.query.filter_by(name=data['name']).first():
            product = Product(**data)
            db.session.add(product)
    
    db.session.commit()
    click.echo('Sample data added successfully.')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
