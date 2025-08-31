#!/bin/bash
set -e

echo "🚀 Starting Llanero Library Management App..."

# Function to check if database tables exist
check_database() {
    python -c "
import sqlite3
import sys
import os

db_path = os.environ.get('DATABASE_URL', 'sqlite:///app.db').replace('sqlite:///', '')
if not os.path.exists(db_path):
    print('Database file does not exist')
    sys.exit(1)

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(\"SELECT name FROM sqlite_master WHERE type='table' AND name='customers'\")
    result = cursor.fetchone()
    conn.close()
    if result is None:
        print('Tables do not exist')
        sys.exit(1)
    else:
        print('Database tables exist')
        sys.exit(0)
except Exception as e:
    print(f'Database check failed: {e}')
    sys.exit(1)
" 2>/dev/null
}

# Check if database exists and has tables
if ! check_database; then
    echo "📊 Initializing database..."
    
    # Initialize database with tables and default data
    python -c "
from run import app
with app.app_context():
    from app import db
    from app.models import Config, Category
    
    # Create all tables
    db.create_all()
    print('✅ Database tables created')
    
    # Add default configuration
    default_configs = [
        ('hourly_rate', '5.00', 'Rate per hour in local currency'),
        ('weekly_subscription_price', '25.00', 'Weekly subscription price'),
        ('monthly_subscription_price', '90.00', 'Monthly subscription price'),
        ('currency_symbol', '$', 'Currency symbol for display'),
        ('library_name', 'Llanero Library', 'Name of the library'),
        ('tax_rate', '0.00', 'Tax rate as decimal (0.15 = 15%)')
    ]
    
    configs_added = 0
    for key, value, description in default_configs:
        if not Config.query.filter_by(key_name=key).first():
            config_item = Config(key_name=key, value=value, description=description)
            db.session.add(config_item)
            configs_added += 1
    
    # Add default categories
    default_categories = [
        ('Beverages', 'Drinks and beverages'),
        ('Snacks', 'Food items and snacks'),
        ('Supplies', 'Library supplies and materials'),
        ('Services', 'Additional services')
    ]
    
    categories_added = 0
    for name, description in default_categories:
        if not Category.query.filter_by(name=name).first():
            category = Category(name=name, description=description)
            db.session.add(category)
            categories_added += 1
    
    db.session.commit()
    print(f'✅ Added {configs_added} configuration items')
    print(f'✅ Added {categories_added} product categories')
    print('🎉 Database initialization completed!')
"
else
    echo "📂 Database already exists and is ready"
fi

echo "🎯 Starting web application..."
echo "🌐 Application will be available at http://localhost:8000"

# Execute the main command
exec "$@"
