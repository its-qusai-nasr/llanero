#!/bin/bash
set -e

echo "🚀 Starting Llanero Library Management App..."

# Create required directories (no permission issues - we're already running as llanero user)
echo "📁 Creating directories..."
mkdir -p /app/instance /app/logs /app/backups /app/uploads

# Simple Python script to initialize database
echo "🗄️  Initializing database..."
python3 << 'PYTHON_SCRIPT'
import os
import sys

# Add the app directory to Python path
sys.path.insert(0, '/app')

from app import create_app, db
from app.models import Config, Category

# Create the Flask app
app = create_app(os.getenv('FLASK_ENV', 'production'))

with app.app_context():
    # Create all database tables
    print("Creating database tables...")
    try:
        db.create_all()
        print("✅ Database tables created successfully!")
    except Exception as e:
        print(f"❌ Error creating database tables: {e}")
        sys.exit(1)
    
    # Add default configuration
    print("Adding default configuration...")
    default_configs = [
        ('hourly_rate', os.getenv('DEFAULT_HOURLY_RATE', '3500'), 'Rate per hour in local currency'),
        ('weekly_subscription_price', os.getenv('DEFAULT_WEEKLY_SUBSCRIPTION', '100000'), 'Weekly subscription price'),
        ('monthly_subscription_price', os.getenv('DEFAULT_MONTHLY_SUBSCRIPTION', '350000'), 'Monthly subscription price'),
        ('currency_symbol', os.getenv('DEFAULT_CURRENCY_SYMBOL', 'SYP'), 'Currency symbol for display'),
        ('library_name', os.getenv('LIBRARY_NAME', 'Llanero Library'), 'Name of the library'),
        ('tax_rate', os.getenv('TAX_RATE', '0.00'), 'Tax rate as decimal (0.15 = 15%)')
    ]
    
    for key, value, description in default_configs:
        existing = Config.query.filter_by(key_name=key).first()
        if not existing:
            config_item = Config(key_name=key, value=value, description=description)
            db.session.add(config_item)
            print(f"  ✓ Added: {key} = {value}")
        else:
            print(f"  • Exists: {key}")
    
    # Add default categories
    print("Adding default categories...")
    default_categories = [
        ('Beverages', 'Drinks and beverages'),
        ('Snacks', 'Food items and snacks'),
        ('Supplies', 'Library supplies and materials'),
        ('Services', 'Additional services')
    ]
    
    for name, description in default_categories:
        existing = Category.query.filter_by(name=name).first()
        if not existing:
            category = Category(name=name, description=description)
            db.session.add(category)
            print(f"  ✓ Added: {name}")
        else:
            print(f"  • Exists: {name}")
    
    # Commit all changes
    try:
        db.session.commit()
        print("✅ Database initialization completed!")
    except Exception as e:
        print(f"❌ Error committing to database: {e}")
        db.session.rollback()
        sys.exit(1)
    
    # Add sample data if requested
    if os.getenv('ADD_SAMPLE_DATA', 'false').lower() == 'true':
        print("\n📦 Adding sample data...")
        from app.models import Customer, Product
        
        # Sample customers
        customers_data = [
            {'full_name': 'Ahmed Hassan', 'mobile_number': '+1234567890', 'email': 'ahmed@example.com'},
            {'full_name': 'Sarah Wilson', 'mobile_number': '+1234567891', 'email': 'sarah@example.com', 
             'subscription_type': 'monthly', 'subscription_status': 'active'},
        ]
        
        for data in customers_data:
            if not Customer.query.filter_by(mobile_number=data['mobile_number']).first():
                customer = Customer(**data)
                db.session.add(customer)
                print(f"  ✓ Added customer: {data['full_name']}")
        
        # Sample products
        beverages_cat = Category.query.filter_by(name='Beverages').first()
        snacks_cat = Category.query.filter_by(name='Snacks').first()
        
        if beverages_cat and snacks_cat:
            products_data = [
                {'name': 'Coffee', 'category_id': beverages_cat.id, 'price': 2500, 'current_stock': 50},
                {'name': 'Tea', 'category_id': beverages_cat.id, 'price': 2000, 'current_stock': 30},
                {'name': 'Sandwich', 'category_id': snacks_cat.id, 'price': 4000, 'current_stock': 15},
            ]
            
            for data in products_data:
                if not Product.query.filter_by(name=data['name']).first():
                    product = Product(**data)
                    db.session.add(product)
                    print(f"  ✓ Added product: {data['name']}")
        
        try:
            db.session.commit()
            print("✅ Sample data added!")
        except Exception as e:
            print(f"⚠️  Warning: Could not add sample data: {e}")
    
    # Final verification
    config_count = Config.query.count()
    category_count = Category.query.count()
    print(f"\n📊 Database ready: {config_count} configs, {category_count} categories")

print("\n✅ Initialization complete!")
PYTHON_SCRIPT

# Check if database file was created
if [ -f "/app/instance/llanero.db" ] || [ -f "/app/instance/llanero_dev.db" ]; then
    echo "✅ Database file created successfully!"
    ls -la /app/instance/*.db 2>/dev/null || true
else
    echo "⚠️  Warning: Database file not found, but tables might be in memory"
fi

# Start the application
echo ""
echo "🌟 Starting application server..."
exec "$@"