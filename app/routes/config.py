"""
Configuration management routes
"""
import os
import csv
import shutil
import zipfile
import tempfile
from datetime import datetime
from io import StringIO, BytesIO
from flask import Blueprint, render_template, request, flash, redirect, url_for, send_file, jsonify, current_app
from werkzeug.utils import secure_filename
from app import db
from app.models import (Config as ConfigModel, Category, Product, Customer, Session, SessionItem, 
                       Order, OrderItem, Expense, StockMovement, SubscriptionPayment)
from decimal import Decimal


def safe_decimal_conversion(value, default='0'):
    """Safely convert a form value to Decimal, handling empty strings and None values"""
    if not value or value == '':
        return Decimal(default)
    try:
        return Decimal(str(value))
    except:
        return Decimal(default)


config = Blueprint('config', __name__)

@config.route('/')
def settings():
    """Main settings page"""
    # Get all configuration values
    configs = ConfigModel.query.order_by(ConfigModel.key_name).all()
    config_dict = {c.key_name: c for c in configs}
    
    # Get database statistics for the Current Configuration section
    customers_count = Customer.query.count()
    products_count = Product.query.count()
    active_sessions_count = Session.query.filter(Session.status.in_(['active', 'paused'])).count()
    
    return render_template('config/settings.html', 
                         configs=config_dict, 
                         config=ConfigModel,
                         app_config=current_app.config,
                         customers_count=customers_count,
                         products_count=products_count,
                         active_sessions_count=active_sessions_count)

@config.route('/update', methods=['POST'])
def update_settings():
    """Update configuration values"""
    try:
        # Update business settings
        ConfigModel.set_value('hourly_rate', request.form.get('hourly_rate', '5.00'))
        ConfigModel.set_value('weekly_subscription_price', request.form.get('weekly_subscription_price', '25.00'))
        ConfigModel.set_value('monthly_subscription_price', request.form.get('monthly_subscription_price', '90.00'))
        ConfigModel.set_value('currency_symbol', request.form.get('currency_symbol', '$'))
        ConfigModel.set_value('library_name', request.form.get('library_name', 'Llanero Library'))
        ConfigModel.set_value('tax_rate', request.form.get('tax_rate', '0.00'))
        
        flash('Settings updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating settings: {str(e)}', 'error')
    
    return redirect(url_for('config.settings'))

@config.route('/categories')
def manage_categories():
    """Manage product categories"""
    categories = Category.query.order_by(Category.name).all()
    return render_template('config/categories.html', categories=categories)

@config.route('/categories/add', methods=['POST'])
def add_category():
    """Add new category"""
    try:
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        
        if not name:
            flash('Category name is required!', 'error')
            return redirect(url_for('config.manage_categories'))
        
        # Check if category already exists
        if Category.query.filter_by(name=name).first():
            flash('Category already exists!', 'warning')
            return redirect(url_for('config.manage_categories'))
        
        category = Category(name=name, description=description)
        db.session.add(category)
        db.session.commit()
        
        flash(f'Category "{name}" added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding category: {str(e)}', 'error')
    
    return redirect(url_for('config.manage_categories'))

@config.route('/categories/<int:category_id>/edit', methods=['POST'])
def edit_category(category_id):
    """Edit category"""
    try:
        category = Category.query.get_or_404(category_id)
        
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        is_active = 'is_active' in request.form
        
        if not name:
            flash('Category name is required!', 'error')
            return redirect(url_for('config.manage_categories'))
        
        # Check if category name already exists (excluding current category)
        existing = Category.query.filter(Category.name == name, Category.id != category_id).first()
        if existing:
            flash('Category name already exists!', 'warning')
            return redirect(url_for('config.manage_categories'))
        
        category.name = name
        category.description = description
        category.is_active = is_active
        
        db.session.commit()
        flash(f'Category "{name}" updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating category: {str(e)}', 'error')
    
    return redirect(url_for('config.manage_categories'))

@config.route('/categories/<int:category_id>/delete', methods=['POST'])
def delete_category(category_id):
    """Delete category"""
    try:
        category = Category.query.get_or_404(category_id)
        
        # Check if category has products
        if category.products:
            flash(f'Cannot delete category "{category.name}" - it has {len(category.products)} products!', 'error')
            return redirect(url_for('config.manage_categories'))
        
        category_name = category.name
        db.session.delete(category)
        db.session.commit()
        
        flash(f'Category "{category_name}" deleted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting category: {str(e)}', 'error')
    
    return redirect(url_for('config.manage_categories'))

@config.route('/products')
def manage_products():
    """Manage products/inventory"""
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category_id', type=int)
    
    query = Product.query
    
    if category_id:
        query = query.filter(Product.category_id == category_id)
    
    products = query.order_by(Product.name).paginate(
        page=page, per_page=20, error_out=False
    )
    
    categories = Category.query.order_by(Category.name).all()
    
    return render_template('config/products.html', 
                         products=products, 
                         categories=categories,
                         selected_category=category_id)

@config.route('/products/add', methods=['GET', 'POST'])
def add_product():
    """Add new product"""
    categories = Category.query.order_by(Category.name).all()
    
    if request.method == 'POST':
        try:
            product = Product(
                name=request.form.get('name', '').strip(),
                category_id=request.form.get('category_id', type=int) or None,
                price=safe_decimal_conversion(request.form.get('price')),
                cost_price=safe_decimal_conversion(request.form.get('cost_price')),
                current_stock=int(request.form.get('current_stock', 0)),
                min_stock_alert=int(request.form.get('min_stock_alert', 5)),
                description=request.form.get('description', '').strip()
            )
            
            # Handle expiry date
            expiry_date = request.form.get('expiry_date')
            if expiry_date:
                from datetime import datetime
                product.expiry_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
            
            db.session.add(product)
            db.session.commit()
            
            flash(f'Product "{product.name}" added successfully!', 'success')
            return redirect(url_for('config.manage_products'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding product: {str(e)}', 'error')
    
    return render_template('config/add_product.html', categories=categories)

@config.route('/products/<int:id>/edit', methods=['GET', 'POST'])
def edit_product(id):
    """Edit product"""
    product = Product.query.get_or_404(id)
    categories = Category.query.order_by(Category.name).all()
    
    if request.method == 'POST':
        try:
            product.name = request.form.get('name', '').strip()
            product.category_id = request.form.get('category_id', type=int) or None
            product.price = safe_decimal_conversion(request.form.get('price'))
            product.cost_price = safe_decimal_conversion(request.form.get('cost_price'))
            product.current_stock = int(request.form.get('current_stock', 0))
            product.min_stock_alert = int(request.form.get('min_stock_alert', 5))
            product.description = request.form.get('description', '').strip()
            product.is_active = bool(request.form.get('is_active'))
            
            # Handle expiry date
            expiry_date = request.form.get('expiry_date')
            if expiry_date:
                from datetime import datetime
                product.expiry_date = datetime.strptime(expiry_date, '%Y-%m-%d').date()
            else:
                product.expiry_date = None
            
            db.session.commit()
            
            flash(f'Product "{product.name}" updated successfully!', 'success')
            return redirect(url_for('config.manage_products'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating product: {str(e)}', 'error')
    
    return render_template('config/edit_product.html', product=product, categories=categories)

@config.route('/backup')
def backup_data():
    """Data backup and export - redirect to settings with backup modal"""
    return redirect(url_for('config.settings') + '#backup')

@config.route('/database')
def database_info():
    """Database information and management"""
    # Get table statistics
    stats = {
        'customers': db.session.query(db.func.count(db.text('*'))).select_from(db.text('customers')).scalar(),
        'sessions': db.session.query(db.func.count(db.text('*'))).select_from(db.text('sessions')).scalar(),
        'orders': db.session.query(db.func.count(db.text('*'))).select_from(db.text('orders')).scalar(),
        'products': db.session.query(db.func.count(db.text('*'))).select_from(db.text('products')).scalar(),
    }
    
    return render_template('config/database.html', stats=stats)

# ===== BACKUP AND RESTORE FUNCTIONALITY =====

@config.route('/backup/download')
def download_backup():
    """Download complete database backup as SQLite file"""
    try:
        # Get the database file path
        db_path = get_database_path()
        if not os.path.exists(db_path):
            flash('Database file not found', 'error')
            return redirect(url_for('config.settings'))
        
        # Create timestamped backup filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f'llanero_backup_{timestamp}.db'
        
        return send_file(db_path, as_attachment=True, download_name=backup_filename, mimetype='application/x-sqlite3')
    
    except Exception as e:
        flash(f'Error creating backup: {str(e)}', 'error')
        return redirect(url_for('config.settings'))

@config.route('/backup/restore', methods=['POST'])
def restore_backup():
    """Restore database from uploaded backup file"""
    try:
        if 'backup_file' not in request.files:
            flash('No backup file selected', 'error')
            return redirect(url_for('config.settings'))
        
        file = request.files['backup_file']
        if file.filename == '':
            flash('No backup file selected', 'error')
            return redirect(url_for('config.settings'))
        
        if not file.filename.endswith('.db'):
            flash('Invalid file type. Please upload a .db file', 'error')
            return redirect(url_for('config.settings'))
        
        # Create backup of current database before restore
        current_db_path = get_database_path()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        pre_restore_backup = f'{current_db_path}.pre_restore_{timestamp}'
        shutil.copy2(current_db_path, pre_restore_backup)
        
        # Save uploaded file temporarily
        filename = secure_filename(file.filename)
        temp_path = os.path.join(tempfile.gettempdir(), filename)
        file.save(temp_path)
        
        # Validate the uploaded database file
        if not validate_backup_file(temp_path):
            os.remove(temp_path)
            flash('Invalid backup file. File does not contain valid database structure', 'error')
            return redirect(url_for('config.settings'))
        
        # Close current database connections
        db.session.remove()
        db.engine.dispose()
        
        # Replace current database with backup
        shutil.copy2(temp_path, current_db_path)
        os.remove(temp_path)
        
        # Reconnect to the new database
        db.engine.dispose()
        
        flash(f'Database successfully restored from backup. Previous database backed up as: {os.path.basename(pre_restore_backup)}', 'success')
        return redirect(url_for('config.settings'))
    
    except Exception as e:
        flash(f'Error restoring backup: {str(e)}', 'error')
        return redirect(url_for('config.settings'))

@config.route('/export/csv/<table_name>')
def export_table_csv(table_name):
    """Export specific table as CSV"""
    try:
        # Define available tables and their models
        table_models = {
            'customers': Customer,
            'sessions': Session,
            'session_items': SessionItem,
            'products': Product,
            'categories': Category,
            'orders': Order,
            'order_items': OrderItem,
            'expenses': Expense,
            'stock_movements': StockMovement,
            'subscription_payments': SubscriptionPayment,
            'config': ConfigModel
        }
        
        if table_name not in table_models:
            flash(f'Table "{table_name}" not found', 'error')
            return redirect(url_for('config.settings'))
        
        model = table_models[table_name]
        data = model.query.all()
        
        # Create CSV content
        output = StringIO()
        if not data:
            flash(f'No data found in table "{table_name}"', 'warning')
            return redirect(url_for('config.settings'))
        
        # Get column names from the first record
        columns = [column.name for column in model.__table__.columns]
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        
        # Write data rows
        for row in data:
            row_dict = {}
            for column in columns:
                value = getattr(row, column)
                # Handle special data types
                if isinstance(value, datetime):
                    value = value.strftime('%Y-%m-%d %H:%M:%S')
                elif isinstance(value, Decimal):
                    value = str(value)
                elif value is None:
                    value = ''
                row_dict[column] = value
            writer.writerow(row_dict)
        
        # Create response
        csv_content = output.getvalue()
        csv_bytes = BytesIO(csv_content.encode('utf-8'))
        csv_bytes.seek(0)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'{table_name}_{timestamp}.csv'
        
        return send_file(
            csv_bytes,
            as_attachment=True,
            download_name=filename,
            mimetype='text/csv'
        )
    
    except Exception as e:
        flash(f'Error exporting {table_name}: {str(e)}', 'error')
        return redirect(url_for('config.settings'))

@config.route('/export/csv/all')
def export_all_csv():
    """Export all tables as CSV files in a ZIP archive"""
    try:
        # Define all tables to export
        table_models = {
            'customers': Customer,
            'sessions': Session,
            'session_items': SessionItem,
            'products': Product,
            'categories': Category,
            'orders': Order,
            'order_items': OrderItem,
            'expenses': Expense,
            'stock_movements': StockMovement,
            'subscription_payments': SubscriptionPayment,
            'config': ConfigModel
        }
        
        # Create temporary directory for CSV files
        temp_dir = tempfile.mkdtemp()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        try:
            # Generate CSV files for each table
            for table_name, model in table_models.items():
                data = model.query.all()
                if not data:
                    continue  # Skip empty tables
                
                # Get column names
                columns = [column.name for column in model.__table__.columns]
                
                # Create CSV file
                csv_path = os.path.join(temp_dir, f'{table_name}.csv')
                with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=columns)
                    writer.writeheader()
                    
                    for row in data:
                        row_dict = {}
                        for column in columns:
                            value = getattr(row, column)
                            if isinstance(value, datetime):
                                value = value.strftime('%Y-%m-%d %H:%M:%S')
                            elif isinstance(value, Decimal):
                                value = str(value)
                            elif value is None:
                                value = ''
                            row_dict[column] = value
                        writer.writerow(row_dict)
            
            # Create ZIP file containing all CSV files
            zip_path = os.path.join(tempfile.gettempdir(), f'llanero_csv_export_{timestamp}.zip')
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(temp_dir):
                    for file in files:
                        if file.endswith('.csv'):
                            file_path = os.path.join(root, file)
                            zipf.write(file_path, file)
            
            # Send the ZIP file
            return send_file(
                zip_path,
                as_attachment=True,
                download_name=f'llanero_csv_export_{timestamp}.zip',
                mimetype='application/zip'
            )
        
        finally:
            # Clean up temporary directory
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    except Exception as e:
        flash(f'Error creating CSV export: {str(e)}', 'error')
        return redirect(url_for('config.settings'))

@config.route('/export/reports/custom', methods=['GET', 'POST'])
def custom_report():
    """Generate custom reports with date filtering"""
    if request.method == 'GET':
        return render_template('config/custom_report.html', config=ConfigModel)
    
    try:
        report_type = request.form.get('report_type')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        
        if not all([report_type, start_date, end_date]):
            flash('Please fill in all required fields', 'error')
            return render_template('config/custom_report.html', config=ConfigModel)
        
        # Convert dates
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
        
        # Generate report based on type
        if report_type == 'sessions':
            data = db.session.query(
                Session.id.label('session_id'), 
                Customer.full_name.label('customer_name'), 
                Session.check_in_time.label('check_in'), 
                Session.check_out_time.label('check_out'),
                Session.duration_hours.label('duration_hours'), 
                Session.hourly_rate.label('hourly_rate'), 
                Session.total_amount.label('total_amount'), 
                Session.status.label('status')
            ).join(Customer).filter(
                Session.check_in_time >= start_dt,
                Session.check_in_time <= end_dt
            ).all()
            
            columns = ['session_id', 'customer_name', 'check_in', 'check_out', 'duration_hours', 'hourly_rate', 'total_amount', 'status']
        
        elif report_type == 'sales':
            data = db.session.query(
                SessionItem.id.label('item_id'), 
                Customer.full_name.label('customer_name'), 
                Product.name.label('product_name'), 
                SessionItem.quantity.label('quantity'),
                SessionItem.unit_price.label('unit_price'), 
                SessionItem.total_price.label('total_price'), 
                Session.check_in_time.label('sale_date')
            ).join(Session).join(Customer).join(Product).filter(
                Session.check_in_time >= start_dt,
                Session.check_in_time <= end_dt
            ).all()
            
            columns = ['item_id', 'customer_name', 'product_name', 'quantity', 'unit_price', 'total_price', 'sale_date']
        
        elif report_type == 'revenue':
            # Revenue summary by date
            data = db.session.query(
                db.func.date(Session.check_in_time).label('date'),
                db.func.sum(Session.total_amount).label('session_revenue'),
                db.func.count(Session.id).label('session_count')
            ).filter(
                Session.check_in_time >= start_dt,
                Session.check_in_time <= end_dt,
                Session.status == 'completed'
            ).group_by(db.func.date(Session.check_in_time)).all()
            
            columns = ['date', 'session_revenue', 'session_count']
        
        else:
            flash('Invalid report type', 'error')
            return render_template('config/custom_report.html', config=ConfigModel)
        
        if not data:
            flash('No data found for the selected date range', 'warning')
            return render_template('config/custom_report.html', config=ConfigModel)
        
        # Generate CSV
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(columns)
        
        for row in data:
            formatted_row = []
            for value in row:
                if isinstance(value, datetime):
                    formatted_row.append(value.strftime('%Y-%m-%d %H:%M:%S'))
                elif isinstance(value, Decimal):
                    formatted_row.append(str(value))
                else:
                    formatted_row.append(str(value) if value is not None else '')
            writer.writerow(formatted_row)
        
        # Send CSV file
        csv_content = output.getvalue()
        csv_bytes = BytesIO(csv_content.encode('utf-8'))
        csv_bytes.seek(0)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'{report_type}_report_{start_date}_to_{end_date}_{timestamp}.csv'
        
        return send_file(
            csv_bytes,
            as_attachment=True,
            download_name=filename,
            mimetype='text/csv'
        )
    
    except Exception as e:
        flash(f'Error generating report: {str(e)}', 'error')
        return render_template('config/custom_report.html', config=ConfigModel)

@config.route('/backup/info')
def backup_info():
    """Get backup and database information"""
    try:
        db_path = get_database_path()
        
        # Get database file size
        db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
        db_size_mb = round(db_size / (1024 * 1024), 2)
        
        # Get table statistics
        tables_info = {}
        table_models = {
            'customers': Customer,
            'sessions': Session,
            'session_items': SessionItem,
            'products': Product,
            'categories': Category,
            'orders': Order,
            'order_items': OrderItem,
            'expenses': Expense,
            'stock_movements': StockMovement,
            'subscription_payments': SubscriptionPayment,
            'config': ConfigModel
        }
        
        for table_name, model in table_models.items():
            tables_info[table_name] = model.query.count()
        
        # Get last modification time
        last_modified = datetime.fromtimestamp(os.path.getmtime(db_path)) if os.path.exists(db_path) else None
        
        return jsonify({
            'success': True,
            'database_size_mb': db_size_mb,
            'last_modified': last_modified.strftime('%Y-%m-%d %H:%M:%S') if last_modified else None,
            'tables': tables_info,
            'total_records': sum(tables_info.values())
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})



# ===== HELPER FUNCTIONS =====

def get_database_path():
    """Get the current database file path"""
    database_uri = current_app.config['SQLALCHEMY_DATABASE_URI']
    if database_uri.startswith('sqlite:///'):
        # Remove 'sqlite:///' prefix and get absolute path
        db_filename = database_uri[10:]  # Remove 'sqlite:///'
        if not os.path.isabs(db_filename):
            # Relative path - join with instance folder
            db_path = os.path.join(current_app.instance_path, db_filename)
        else:
            db_path = db_filename
    else:
        raise ValueError('Backup functionality only supports SQLite databases')
    
    return db_path

def validate_backup_file(file_path):
    """Validate that the backup file is a valid SQLite database with expected tables"""
    try:
        import sqlite3
        
        # Try to connect and query the database
        conn = sqlite3.connect(file_path)
        cursor = conn.cursor()
        
        # Check if it's a valid SQLite database
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        # Expected core tables
        expected_tables = ['customers', 'sessions', 'products', 'config']
        
        # Check if core tables exist
        for table in expected_tables:
            if table not in tables:
                conn.close()
                return False
        
        conn.close()
        return True
    
    except Exception:
        return False
