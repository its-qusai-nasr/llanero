"""
Order management routes (snacks, beverages, purchases)
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from app import db
from app.models import Order, OrderItem, Product, Customer, Session, StockMovement
from datetime import datetime

orders = Blueprint('orders', __name__)

@orders.route('/')
def list_orders():
    """List all orders with filters"""
    page = request.args.get('page', 1, type=int)
    customer_id = request.args.get('customer_id', type=int)
    status_filter = request.args.get('status', '', type=str)
    
    query = Order.query
    
    if customer_id:
        query = query.filter(Order.customer_id == customer_id)
    
    if status_filter:
        query = query.filter(Order.payment_status == status_filter)
    
    orders = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('orders/list.html', 
                         orders=orders,
                         customer_id=customer_id,
                         status_filter=status_filter)

@orders.route('/create', methods=['GET', 'POST'])
def create_order():
    """Create a new order"""
    customer_id = request.args.get('customer_id', type=int)
    session_id = request.args.get('session_id', type=int)
    
    if request.method == 'POST':
        try:
            customer_id = request.form.get('customer_id', type=int)
            session_id = request.form.get('session_id', type=int) or None
            
            customer = Customer.query.get_or_404(customer_id)
            
            # Create order
            order = Order(
                customer_id=customer.id,
                session_id=session_id,
                total_amount=0.00,  # Will be calculated
                payment_method=request.form.get('payment_method', 'cash'),
                notes=request.form.get('notes', '').strip()
            )
            
            db.session.add(order)
            db.session.flush()  # Get order ID
            
            # Process order items
            total_amount = 0.00
            items_data = request.form.getlist('items')
            
            for item_data in items_data:
                if not item_data.strip():
                    continue
                    
                product_id, quantity = item_data.split(':')
                product_id = int(product_id)
                quantity = int(quantity)
                
                product = Product.query.get(product_id)
                if not product or not product.is_active:
                    continue
                
                if product.current_stock < quantity:
                    flash(f'Not enough stock for {product.name}. Available: {product.current_stock}', 'warning')
                    continue
                
                # Create order item
                item_total = float(product.price) * quantity
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    quantity=quantity,
                    unit_price=product.price,
                    total_price=item_total
                )
                
                db.session.add(order_item)
                total_amount += item_total
                
                # Update stock
                product.current_stock -= quantity
                
                # Record stock movement
                stock_movement = StockMovement(
                    product_id=product.id,
                    movement_type='out',
                    quantity=quantity,
                    previous_stock=product.current_stock + quantity,
                    new_stock=product.current_stock,
                    reference_id=order.id,
                    reference_type='order'
                )
                db.session.add(stock_movement)
            
            # Update order total
            order.total_amount = total_amount
            order.payment_status = 'paid'  # Assuming immediate payment
            
            db.session.commit()
            
            flash(f'Order created successfully! Total: ${total_amount:.2f}', 'success')
            return redirect(url_for('orders.view_order', id=order.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating order: {str(e)}', 'error')
    
    # Get customer and session if provided
    customer = None
    session = None
    
    if customer_id:
        customer = Customer.query.get(customer_id)
    
    if session_id:
        session = Session.query.get(session_id)
        if session:
            customer = session.customer
    
    # Get available products grouped by category
    products = Product.query.filter(
        Product.is_active == True,
        Product.current_stock > 0
    ).order_by('category_id', 'name').all()
    
    # Group by category
    products_by_category = {}
    for product in products:
        category_name = product.category.name if product.category else 'Other'
        if category_name not in products_by_category:
            products_by_category[category_name] = []
        products_by_category[category_name].append(product)
    
    return render_template('orders/create.html',
                         customer=customer,
                         session=session,
                         products_by_category=products_by_category)

@orders.route('/<int:id>')
def view_order(id):
    """View order details"""
    order = Order.query.get_or_404(id)
    return render_template('orders/view.html', order=order)

@orders.route('/quick_order', methods=['POST'])
def quick_order():
    """Quick order creation via AJAX"""
    try:
        customer_id = request.json.get('customer_id')
        session_id = request.json.get('session_id')
        items = request.json.get('items', [])  # [{"product_id": 1, "quantity": 2}, ...]
        
        customer = Customer.query.get_or_404(customer_id)
        
        # Create order
        order = Order(
            customer_id=customer.id,
            session_id=session_id,
            total_amount=0.00,
            payment_method='cash',
            payment_status='paid'
        )
        
        db.session.add(order)
        db.session.flush()
        
        total_amount = 0.00
        
        for item_data in items:
            product_id = item_data['product_id']
            quantity = item_data['quantity']
            
            product = Product.query.get(product_id)
            if not product or product.current_stock < quantity:
                continue
            
            # Create order item
            item_total = float(product.price) * quantity
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=quantity,
                unit_price=product.price,
                total_price=item_total
            )
            
            db.session.add(order_item)
            total_amount += item_total
            
            # Update stock
            product.current_stock -= quantity
        
        order.total_amount = total_amount
        db.session.commit()
        
        return jsonify({
            'success': True,
            'order_id': order.id,
            'total_amount': float(total_amount)
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

@orders.route('/pos')
def pos():
    """Point of Sale interface"""
    # Get available products
    products = Product.query.filter(
        Product.is_active == True,
        Product.current_stock > 0
    ).order_by('category_id', 'name').all()
    
    # Group by category
    products_by_category = {}
    for product in products:
        category_name = product.category.name if product.category else 'Other'
        if category_name not in products_by_category:
            products_by_category[category_name] = []
        products_by_category[category_name].append(product)
    
    return render_template('orders/pos.html', 
                         products_by_category=products_by_category)
