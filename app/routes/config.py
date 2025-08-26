"""
Configuration management routes
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for
from app import db
from app.models import Config as ConfigModel, Category, Product
from decimal import Decimal

config = Blueprint('config', __name__)

@config.route('/')
def settings():
    """Main settings page"""
    # Get all configuration values
    configs = ConfigModel.query.order_by(ConfigModel.key_name).all()
    config_dict = {c.key_name: c for c in configs}
    
    return render_template('config/settings.html', configs=config_dict)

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
                price=Decimal(str(request.form.get('price', 0))),
                cost_price=Decimal(str(request.form.get('cost_price', 0))),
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
            product.price = Decimal(str(request.form.get('price', 0)))
            product.cost_price = Decimal(str(request.form.get('cost_price', 0)))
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
    """Data backup and export"""
    return render_template('config/backup.html')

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
