#!/usr/bin/env python3
"""
Llanero Library Management System - Database Repopulation Script

This script repopulates the database with fresh data based on:
1. Configuration values from config.py and .env file
2. Customizable sample data that you can easily modify
3. Environment-dependent settings

Usage: python repopulate_database.py [--keep-data] [--config-only]

Options:
  --keep-data    Keep existing data, only add missing configs
  --config-only  Only populate configuration, skip sample data
"""

import os
import sys
import argparse
from datetime import datetime, date, timedelta
from decimal import Decimal

# Add project directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import (
    Config, Customer, Session, Order, OrderItem, 
    Product, Category, Expense, SubscriptionPayment, StockMovement
)
from config import config as app_config


class DatabaseRepopulator:
    """Human-friendly database repopulation with easy customization"""
    
    def __init__(self, keep_data=False, config_only=False):
        self.keep_data = keep_data
        self.config_only = config_only
        self.app = None
        
        # Read current configuration from config.py and .env
        self.load_config_values()
        
    def load_config_values(self):
        """Load configuration values from config.py and environment"""
        print("📖 Reading configuration from config.py and .env file...")
        
        # Create temporary app to access config
        temp_app = create_app()
        
        # Extract values from Flask config (which reads from .env)
        with temp_app.app_context():
            self.config_values = {
                # Core business settings
                'library_name': temp_app.config.get('LIBRARY_NAME', 'Llanero Library'),
                'hourly_rate': str(temp_app.config.get('DEFAULT_HOURLY_RATE', 5.00)),
                'weekly_subscription_price': str(temp_app.config.get('DEFAULT_WEEKLY_SUBSCRIPTION', 25.00)),
                'monthly_subscription_price': str(temp_app.config.get('DEFAULT_MONTHLY_SUBSCRIPTION', 90.00)),
                'currency_symbol': temp_app.config.get('DEFAULT_CURRENCY_SYMBOL', '$'),
                'timezone': temp_app.config.get('DEFAULT_TIMEZONE', 'UTC'),
                
                # Additional business settings (with sensible defaults)
                'tax_rate': '0.00',
                'low_stock_threshold': '10',
                'session_timeout_hours': '12',
                'backup_enabled': 'true',
                'email_notifications': 'false',
                'receipt_footer': 'Thank you for visiting!',
                'membership_grace_period': '3',
                'max_concurrent_sessions': '1',
                
                # System settings
                'items_per_page': str(temp_app.config.get('ITEMS_PER_PAGE', 20)),
            }
            
        print(f"   ✅ Loaded {len(self.config_values)} configuration values")
        for key, value in self.config_values.items():
            print(f"      {key}: {value}")

    # =========================================================================
    # CONFIGURATION SECTION - Modify these values as needed
    # =========================================================================
    
    def get_sample_categories(self):
        """
        Define sample product categories
        Format: (name, description)
        
        🔧 CUSTOMIZE: Add/remove/modify categories here
        """
        return [
            ('Food & Beverages', 'Snacks, drinks, and light meals'),
            ('Stationery', 'Pens, notebooks, paper, and office supplies'),
            ('Books & Magazines', 'Books for sale, magazines, and reading materials'),
            ('Electronics', 'Phone chargers, headphones, and tech accessories'),
            ('Personal Care', 'Basic hygiene and personal care items'),
            ('Games & Entertainment', 'Board games, cards, and entertainment items'),
            ('Coffee & Tea', 'Premium coffee and tea selection'),
        ]
    
    def get_sample_products(self):
        """
        Define sample products with pricing and inventory
        Format: (name, category_name, price, cost_price, stock, min_stock_alert, description)
        
        🔧 CUSTOMIZE: Add/remove/modify products and pricing here
        """
        return [
            # Food & Beverages
            ('Espresso Coffee', 'Food & Beverages', 3.50, 1.20, 50, 10, 'Rich Italian espresso'),
            ('Cappuccino', 'Food & Beverages', 4.00, 1.50, 40, 8, 'Classic cappuccino with steamed milk'),
            ('Fresh Croissant', 'Food & Beverages', 2.50, 1.00, 20, 5, 'Buttery French croissant'),
            ('Bottled Water', 'Food & Beverages', 1.50, 0.50, 100, 25, 'Premium spring water'),
            ('Energy Drink', 'Food & Beverages', 3.50, 1.75, 30, 8, 'Natural energy boost'),
            
            # Stationery
            ('Premium Ballpoint Pen', 'Stationery', 2.00, 0.60, 80, 20, 'Smooth writing pen'),
            ('A5 Notebook', 'Stationery', 4.50, 2.00, 25, 5, 'High-quality lined notebook'),
            ('Highlighter Set', 'Stationery', 3.00, 1.20, 40, 10, 'Set of 4 colored highlighters'),
            ('Sticky Notes', 'Stationery', 2.50, 1.00, 35, 8, 'Multi-color sticky notes'),
            ('Mechanical Pencil', 'Stationery', 1.50, 0.50, 60, 15, 'Precision mechanical pencil'),
            
            # Books & Magazines
            ('Programming Guide', 'Books & Magazines', 29.99, 15.00, 8, 2, 'Comprehensive programming handbook'),
            ('Business Weekly', 'Books & Magazines', 4.99, 2.00, 15, 3, 'Latest business insights'),
            ('Study Planner', 'Books & Magazines', 12.99, 6.00, 12, 3, 'Academic planning journal'),
            
            # Electronics
            ('USB-C Charger', 'Electronics', 15.99, 6.00, 15, 3, 'Fast charging USB-C cable'),
            ('Wireless Earbuds', 'Electronics', 24.99, 10.00, 10, 2, 'Premium wireless earbuds'),
            ('Phone Stand', 'Electronics', 8.99, 3.50, 25, 5, 'Adjustable phone stand'),
            ('Power Bank', 'Electronics', 19.99, 8.00, 12, 3, '10000mAh portable charger'),
            
            # Personal Care
            ('Hand Sanitizer', 'Personal Care', 3.50, 1.50, 50, 12, 'Antibacterial hand sanitizer'),
            ('Face Masks (5pk)', 'Personal Care', 4.99, 2.00, 100, 25, 'Disposable face masks'),
            ('Tissues Pack', 'Personal Care', 2.50, 1.00, 60, 15, 'Soft facial tissues'),
            
            # Games & Entertainment
            ('Playing Cards', 'Games & Entertainment', 5.99, 2.50, 20, 4, 'Premium playing cards'),
            ('Puzzle Book', 'Games & Entertainment', 7.99, 3.50, 15, 3, 'Brain training puzzles'),
            ('Chess Set', 'Games & Entertainment', 24.99, 12.00, 5, 1, 'Wooden chess set'),
        ]
    
    def get_sample_customers(self):
        """
        Define sample customers
        Format: (full_name, mobile_number, email, notes)
        
        🔧 CUSTOMIZE: Add/remove/modify sample customers here
        Note: mobile_number can be None for customers without phones
        """
        return [
            ('Alice Johnson', '555-0101', 'alice.johnson@email.com', 'Regular customer, prefers morning sessions'),
            ('Bob Smith', '555-0102', 'bob.smith@email.com', 'Student, usually comes for study sessions'),
            ('Carol Davis', None, 'carol.davis@email.com', 'Remote worker, long afternoon sessions'),
            ('David Wilson', '555-0104', None, 'Prefers cash payments, evening visits'),
            ('Emma Brown', None, None, 'Walk-in customer, occasional visitor'),
            ('Frank Miller', '555-0106', 'frank.miller@email.com', 'Monthly subscriber, business meetings'),
            ('Grace Lee', '555-0107', 'grace.lee@email.com', 'Writer, quiet corner preference'),
            ('Henry Taylor', '555-0108', 'henry.taylor@email.com', 'Tech enthusiast, uses electronics section'),
        ]
    
    def get_sample_expenses(self):
        """
        Define sample business expenses
        Format: (reason, amount, category, notes, days_ago)
        
        🔧 CUSTOMIZE: Add/remove/modify sample expenses here
        """
        return [
            ('Monthly Rent', 800.00, 'Operating', 'Office space rental', 5),
            ('Electricity Bill', 120.00, 'Operating', 'Monthly electricity usage', 3),
            ('Internet & WiFi', 85.00, 'Operating', 'High-speed internet service', 7),
            ('Coffee Inventory', 250.00, 'Inventory', 'Premium coffee bean supply', 2),
            ('Stationery Stock', 180.00, 'Inventory', 'Office supplies restock', 4),
            ('Social Media Ads', 150.00, 'Marketing', 'Facebook and Instagram promotion', 1),
            ('Equipment Maintenance', 95.00, 'Maintenance', 'Coffee machine servicing', 6),
            ('Cleaning Supplies', 65.00, 'Operating', 'Sanitization and cleaning products', 8),
        ]

    # =========================================================================
    # DATABASE OPERATIONS - Usually no need to modify below this line
    # =========================================================================
    
    def clean_database(self):
        """Remove existing database and create fresh schema"""
        if self.keep_data:
            print("⚠️  Keeping existing data, skipping database cleanup")
            return
            
        print("🗑️  Cleaning database...")
        
        # Remove database files
        db_files = [
            'instance/llanero_dev.db',
            'instance/llanero.db',
            'llanero_dev.db',
            'llanero.db'
        ]
        
        removed_count = 0
        for db_file in db_files:
            if os.path.exists(db_file):
                os.remove(db_file)
                print(f"   ✅ Removed: {db_file}")
                removed_count += 1
        
        if removed_count == 0:
            print("   ℹ️  No existing database files found")
    
    def create_schema(self):
        """Create fresh database schema"""
        print("🔧 Creating database schema...")
        
        self.app = create_app()
        with self.app.app_context():
            # Create all tables
            db.create_all()
            print("   ✅ All database tables created")
            print("   📱 Mobile number field is optional (nullable)")
    
    def populate_configurations(self):
        """Populate configuration values from config.py and .env"""
        print("⚙️  Populating configuration values...")
        
        with self.app.app_context():
            configs_added = 0
            
            for key, value in self.config_values.items():
                # Add description based on key name
                descriptions = {
                    'library_name': 'Name of the library/business',
                    'hourly_rate': 'Rate per hour for library usage',
                    'weekly_subscription_price': 'Weekly subscription price',
                    'monthly_subscription_price': 'Monthly subscription price',
                    'currency_symbol': 'Currency symbol for display',
                    'timezone': 'Default timezone for the application',
                    'tax_rate': 'Tax rate as decimal (0.15 = 15%)',
                    'low_stock_threshold': 'Minimum stock level for alerts',
                    'session_timeout_hours': 'Auto-logout inactive sessions after X hours',
                    'backup_enabled': 'Enable automatic database backups',
                    'email_notifications': 'Enable email notifications',
                    'receipt_footer': 'Footer text for receipts',
                    'membership_grace_period': 'Days of grace period for expired subscriptions',
                    'max_concurrent_sessions': 'Maximum concurrent sessions per customer',
                    'items_per_page': 'Number of items to display per page',
                }
                
                description = descriptions.get(key, f'Configuration value for {key}')
                
                # Check if config already exists
                existing_config = Config.query.filter_by(key_name=key).first()
                if existing_config and self.keep_data:
                    print(f"   ⏭️  Skipping existing: {key}")
                    continue
                
                Config.set_value(key, value, description)
                print(f"   ✅ {key}: {value}")
                configs_added += 1
            
            print(f"   🎉 {configs_added} configurations added/updated")
    
    def populate_sample_categories(self):
        """Add sample product categories"""
        if self.config_only:
            return
            
        print("📂 Adding sample categories...")
        
        with self.app.app_context():
            categories = self.get_sample_categories()
            added = 0
            
            for name, description in categories:
                # Check if category already exists
                existing = Category.query.filter_by(name=name).first()
                if existing and self.keep_data:
                    print(f"   ⏭️  Skipping existing: {name}")
                    continue
                
                if not existing:
                    category = Category(name=name, description=description)
                    db.session.add(category)
                    print(f"   ✅ {name}")
                    added += 1
            
            if added > 0:
                db.session.commit()
            print(f"   🎉 {added} new categories added")
    
    def populate_sample_products(self):
        """Add sample products"""
        if self.config_only:
            return
            
        print("🛍️  Adding sample products...")
        
        with self.app.app_context():
            products_data = self.get_sample_products()
            added = 0
            
            for name, category_name, price, cost, stock, min_stock, desc in products_data:
                # Check if product already exists
                existing = Product.query.filter_by(name=name).first()
                if existing and self.keep_data:
                    print(f"   ⏭️  Skipping existing: {name}")
                    continue
                
                if not existing:
                    # Find category
                    category = Category.query.filter_by(name=category_name).first()
                    if not category:
                        print(f"   ⚠️  Category '{category_name}' not found for {name}")
                        continue
                    
                    product = Product(
                        name=name,
                        category_id=category.id,
                        price=Decimal(str(price)),
                        cost_price=Decimal(str(cost)),
                        current_stock=stock,
                        min_stock_alert=min_stock,
                        description=desc,
                        is_active=True
                    )
                    db.session.add(product)
                    print(f"   ✅ {name} - {self.config_values['currency_symbol']}{price}")
                    added += 1
            
            if added > 0:
                db.session.commit()
            print(f"   🎉 {added} new products added")
    
    def populate_sample_customers(self):
        """Add sample customers"""
        if self.config_only:
            return
            
        print("👥 Adding sample customers...")
        
        with self.app.app_context():
            customers_data = self.get_sample_customers()
            added = 0
            
            for full_name, mobile, email, notes in customers_data:
                # Check if customer already exists
                existing = Customer.query.filter_by(full_name=full_name).first()
                if existing and self.keep_data:
                    print(f"   ⏭️  Skipping existing: {full_name}")
                    continue
                
                if not existing:
                    customer = Customer(
                        full_name=full_name,
                        mobile_number=mobile,
                        email=email,
                        notes=notes
                    )
                    db.session.add(customer)
                    phone_display = mobile or 'No phone'
                    print(f"   ✅ {full_name} - {phone_display}")
                    added += 1
            
            if added > 0:
                db.session.commit()
            print(f"   🎉 {added} new customers added")
    
    def populate_sample_expenses(self):
        """Add sample expenses"""
        if self.config_only:
            return
            
        print("💰 Adding sample expenses...")
        
        with self.app.app_context():
            expenses_data = self.get_sample_expenses()
            added = 0
            
            for reason, amount, category, notes, days_ago in expenses_data:
                # Calculate expense date
                expense_date = date.today() - timedelta(days=days_ago)
                
                # Check if expense already exists
                existing = Expense.query.filter_by(
                    reason=reason, 
                    expense_date=expense_date
                ).first()
                if existing and self.keep_data:
                    print(f"   ⏭️  Skipping existing: {reason}")
                    continue
                
                if not existing:
                    expense = Expense(
                        reason=reason,
                        amount=Decimal(str(amount)),
                        category=category,
                        notes=notes,
                        expense_date=expense_date
                    )
                    db.session.add(expense)
                    print(f"   ✅ {reason} - {self.config_values['currency_symbol']}{amount}")
                    added += 1
            
            if added > 0:
                db.session.commit()
            print(f"   🎉 {added} new expense records added")
    
    def display_summary(self):
        """Display repopulation summary"""
        print("\n📊 Database Population Summary")
        print("=" * 50)
        
        with self.app.app_context():
            # Count records
            config_count = Config.query.count()
            customer_count = Customer.query.count()
            category_count = Category.query.count()
            product_count = Product.query.count()
            expense_count = Expense.query.count()
            
            print(f"\n⚙️  Configuration: {config_count} items")
            print(f"   📚 Library Name: {self.config_values['library_name']}")
            print(f"   💰 Hourly Rate: {self.config_values['currency_symbol']}{self.config_values['hourly_rate']}")
            print(f"   📅 Weekly Sub: {self.config_values['currency_symbol']}{self.config_values['weekly_subscription_price']}")
            print(f"   📅 Monthly Sub: {self.config_values['currency_symbol']}{self.config_values['monthly_subscription_price']}")
            
            if not self.config_only:
                print(f"\n👥 Customers: {customer_count} records")
                with_phone = Customer.query.filter(Customer.mobile_number.isnot(None)).count()
                without_phone = Customer.query.filter(Customer.mobile_number.is_(None)).count()
                print(f"   📱 With phone: {with_phone}")
                print(f"   📵 Without phone: {without_phone}")
                
                print(f"\n📂 Categories: {category_count}")
                print(f"🛍️  Products: {product_count}")
                print(f"💰 Expenses: {expense_count}")
            
            print(f"\n🎉 Database repopulation complete!")
            print(f"🌐 Application ready at: http://localhost:5000")
    
    def run(self):
        """Execute the complete repopulation process"""
        print("🚀 Llanero Library Management System - Database Repopulation")
        print("=" * 65)
        print(f"Mode: {'Config Only' if self.config_only else 'Full Repopulation'}")
        print(f"Data: {'Preserving Existing' if self.keep_data else 'Fresh Start'}")
        print("=" * 65)
        
        try:
            # Step 1: Clean database (unless keeping data)
            self.clean_database()
            
            # Step 2: Create schema
            self.create_schema()
            
            # Step 3: Populate configurations (always)
            self.populate_configurations()
            
            # Step 4: Populate sample data (unless config-only)
            if not self.config_only:
                self.populate_sample_categories()
                self.populate_sample_products()
                self.populate_sample_customers()
                self.populate_sample_expenses()
            
            # Step 5: Display summary
            self.display_summary()
            
            return 0
            
        except Exception as e:
            print(f"\n❌ Error during repopulation: {str(e)}")
            import traceback
            traceback.print_exc()
            return 1


def main():
    """Main entry point with command line arguments"""
    parser = argparse.ArgumentParser(
        description='Repopulate Llanero Library Management System database'
    )
    parser.add_argument(
        '--keep-data', 
        action='store_true',
        help='Keep existing data, only add missing items'
    )
    parser.add_argument(
        '--config-only',
        action='store_true', 
        help='Only populate configuration values, skip sample data'
    )
    
    args = parser.parse_args()
    
    # Create and run repopulator
    repopulator = DatabaseRepopulator(
        keep_data=args.keep_data,
        config_only=args.config_only
    )
    
    return repopulator.run()


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
