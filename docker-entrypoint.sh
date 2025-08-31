#!/bin/bash
set -e

echo "Starting Llanero Library Management App..."

# Function to wait for database
wait_for_db() {
    echo "Checking database connection..."
    python << END
import sys
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
import time
import os

db_url = os.environ.get('DATABASE_URL', 'sqlite:///instance/llanero.db')
engine = create_engine(db_url)

for i in range(30):
    try:
        conn = engine.connect()
        conn.close()
        print("Database is ready!")
        sys.exit(0)
    except OperationalError:
        print(f"Waiting for database... attempt {i+1}/30")
        time.sleep(1)

print("Database connection failed!")
sys.exit(1)
END
}

# Initialize Flask app context for database operations
init_database() {
    echo "Initializing database..."
    python << END
import os
import sys
from app import create_app, db
from app.models import Config, Category

# Create Flask app
app = create_app(os.getenv('FLASK_ENV', 'production'))

with app.app_context():
    # Create all tables
    db.create_all()
    print("Database tables created successfully.")
    
    # Add default configuration if not exists
    default_configs = [
        ('hourly_rate', os.getenv('DEFAULT_HOURLY_RATE', '3500'), 'Rate per hour in local currency'),
        ('weekly_subscription_price', os.getenv('DEFAULT_WEEKLY_SUBSCRIPTION', '100000'), 'Weekly subscription price'),
        ('monthly_subscription_price', os.getenv('DEFAULT_MONTHLY_SUBSCRIPTION', '350000'), 'Monthly subscription price'),
        ('currency_symbol', os.getenv('DEFAULT_CURRENCY_SYMBOL', 'SYP'), 'Currency symbol for display'),
        ('library_name', os.getenv('LIBRARY_NAME', 'Llanero Library'), 'Name of the library'),
        ('tax_rate', os.getenv('TAX_RATE', '0.00'), 'Tax rate as decimal (0.15 = 15%)')
    ]
    
    for key, value, description in default_configs:
        if not Config.query.filter_by(key_name=key).first():
            config_item = Config(key_name=key, value=value, description=description)
            db.session.add(config_item)
            print(f"Added config: {key} = {value}")
    
    # Add default categories if not exists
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
            print(f"Added category: {name}")
    
    # Commit all changes
    db.session.commit()
    print("Database initialization completed successfully!")

# Check if we should add sample data
if os.getenv('ADD_SAMPLE_DATA', 'false').lower() == 'true':
    from app.models import Customer, Product
    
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
            print(f"Added sample customer: {data['full_name']}")
    
    # Add sample products
    beverages_cat = Category.query.filter_by(name='Beverages').first()
    snacks_cat = Category.query.filter_by(name='Snacks').first()
    
    products_data = [
        {'name': 'Coffee', 'category_id': beverages_cat.id if beverages_cat else None, 'price': 2500, 'current_stock': 50},
        {'name': 'Tea', 'category_id': beverages_cat.id if beverages_cat else None, 'price': 2000, 'current_stock': 30},
        {'name': 'Water Bottle', 'category_id': beverages_cat.id if beverages_cat else None, 'price': 1500, 'current_stock': 25},
        {'name': 'Sandwich', 'category_id': snacks_cat.id if snacks_cat else None, 'price': 4000, 'current_stock': 15},
        {'name': 'Cookies', 'category_id': snacks_cat.id if snacks_cat else None, 'price': 1500, 'current_stock': 20},
        {'name': 'Chips', 'category_id': snacks_cat.id if snacks_cat else None, 'price': 2000, 'current_stock': 10}
    ]
    
    for data in products_data:
        if not Product.query.filter_by(name=data['name']).first():
            product = Product(**data)
            db.session.add(product)
            print(f"Added sample product: {data['name']}")
    
    db.session.commit()
    print("Sample data added successfully!")
END
}

# Main execution
echo "Preparing Llanero Library Management App..."

# Ensure required directories exist with proper permissions
mkdir -p /app/instance /app/logs /app/backups /app/uploads

# Wait for database to be ready
wait_for_db

# Check if database needs initialization
if [ ! -f "/app/instance/.initialized" ]; then
    echo "First run detected. Initializing database..."
    init_database
    
    # Mark as initialized
    touch /app/instance/.initialized
    echo "Database initialization completed."
else
    echo "Database already initialized. Skipping initialization."
fi

# Apply any pending migrations (if using Flask-Migrate)
if [ -d "/app/migrations" ]; then
    echo "Applying database migrations..."
    flask db upgrade || echo "No migrations to apply or migrations not configured."
fi

# Execute the main command
echo "Starting application server..."
exec "$@"
