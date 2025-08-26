"""
Customer management routes
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from app import db
from app.models import Customer, Session, Order, SubscriptionPayment, Config
from datetime import datetime, date, timedelta
from decimal import Decimal

customers = Blueprint('customers', __name__)

@customers.route('/')
def list_customers():
    """List all customers with search and filter options"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    subscription_filter = request.args.get('subscription', '', type=str)
    
    query = Customer.query
    
    # Apply search filter
    if search:
        query = query.filter(
            db.or_(
                Customer.full_name.contains(search),
                Customer.mobile_number.contains(search),
                Customer.email.contains(search)
            )
        )
    
    # Apply subscription filter
    if subscription_filter:
        query = query.filter(Customer.subscription_status == subscription_filter)
    
    customers = query.order_by(Customer.full_name).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('customers/list.html', 
                         customers=customers, 
                         search=search,
                         subscription_filter=subscription_filter)

@customers.route('/add', methods=['GET', 'POST'])
def add_customer():
    """Add new customer"""
    if request.method == 'POST':
        try:
            # Handle optional mobile number
            mobile_number = request.form.get('mobile_number', '').strip()
            mobile_number = mobile_number if mobile_number else None
            
            customer = Customer(
                full_name=request.form['full_name'].strip(),
                mobile_number=mobile_number,
                email=request.form.get('email', '').strip() or None,
                notes=request.form.get('notes', '').strip()
            )
            
            db.session.add(customer)
            db.session.commit()
            
            # Check if user wants to add and check-in immediately
            if request.form.get('add_and_checkin'):
                flash(f'Customer {customer.full_name} added successfully! Redirecting to check-in...', 'success')
                return redirect(url_for('sessions.checkin', customer_id=customer.id))
            else:
                flash(f'Customer {customer.full_name} added successfully!', 'success')
                return redirect(url_for('customers.view_customer', id=customer.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding customer: {str(e)}', 'error')
    
    return render_template('customers/add.html')

@customers.route('/<int:id>')
def view_customer(id):
    """View customer details"""
    customer = Customer.query.get_or_404(id)
    
    # Get recent sessions
    recent_sessions = customer.sessions.order_by(
        Session.check_in_time.desc()
    ).limit(10).all()
    
    # Get recent orders
    recent_orders = customer.orders.order_by(
        Order.created_at.desc()
    ).limit(10).all()
    
    # Calculate monthly stats
    today = date.today()
    this_month_start = date(today.year, today.month, 1)
    monthly_spending = customer.get_monthly_spending(today.year, today.month)
    
    return render_template('customers/view.html',
                         customer=customer,
                         recent_sessions=recent_sessions,
                         recent_orders=recent_orders,
                         monthly_spending=monthly_spending)

@customers.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit_customer(id):
    """Edit customer information"""
    customer = Customer.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            # Handle optional mobile number
            mobile_number = request.form.get('mobile_number', '').strip()
            mobile_number = mobile_number if mobile_number else None
            
            customer.full_name = request.form['full_name'].strip()
            customer.mobile_number = mobile_number
            customer.email = request.form.get('email', '').strip() or None
            customer.notes = request.form.get('notes', '').strip()
            customer.updated_at = datetime.utcnow()
            
            db.session.commit()
            flash(f'Customer {customer.full_name} updated successfully!', 'success')
            return redirect(url_for('customers.view_customer', id=customer.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating customer: {str(e)}', 'error')
    
    return render_template('customers/edit.html', customer=customer)

@customers.route('/<int:id>/subscription', methods=['GET', 'POST'])
def manage_subscription(id):
    """Manage customer subscription"""
    customer = Customer.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            subscription_type = request.form['subscription_type']
            
            if subscription_type == 'none':
                customer.subscription_type = 'none'
                customer.subscription_status = 'inactive'
                customer.subscription_start_date = None
                customer.subscription_end_date = None
            else:
                # Calculate subscription period
                start_date = date.today()
                if subscription_type == 'weekly':
                    end_date = start_date + timedelta(days=7)
                    amount = Decimal(str(request.form.get('weekly_price', 25.00)))
                else:  # monthly
                    end_date = start_date + timedelta(days=30)
                    amount = Decimal(str(request.form.get('monthly_price', 90.00)))
                
                customer.subscription_type = subscription_type
                customer.subscription_status = 'active'
                customer.subscription_start_date = start_date
                customer.subscription_end_date = end_date
                
                # Record payment
                payment = SubscriptionPayment(
                    customer_id=customer.id,
                    subscription_type=subscription_type,
                    amount=amount,
                    start_date=start_date,
                    end_date=end_date,
                    payment_method=request.form.get('payment_method', 'cash')
                )
                db.session.add(payment)
            
            customer.updated_at = datetime.utcnow()
            db.session.commit()
            
            flash('Subscription updated successfully!', 'success')
            return redirect(url_for('customers.view_customer', id=customer.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating subscription: {str(e)}', 'error')
    
    # Get recent subscription payments
    recent_payments = customer.subscription_payments.order_by(SubscriptionPayment.created_at.desc()).limit(10).all()
    
    return render_template('customers/subscription.html', 
                         customer=customer,
                         recent_payments=recent_payments,
                         config=Config)

@customers.route('/search_ajax')
def search_ajax():
    """AJAX search for customers"""
    query = request.args.get('q', '', type=str)
    
    if len(query) < 2:
        return jsonify([])
    
    customers = Customer.query.filter(
        db.or_(
            Customer.full_name.contains(query),
            Customer.mobile_number.contains(query)
        )
    ).limit(10).all()
    
    results = [{
        'id': c.id,
        'name': c.full_name,
        'mobile': c.mobile_number,
        'has_subscription': c.has_active_subscription,
        'current_session': c.current_session.id if c.current_session else None
    } for c in customers]
    
    return jsonify(results)
