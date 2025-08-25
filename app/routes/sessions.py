"""
Session management routes (check-in/check-out)
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from app import db
from app.models import Customer, Session, Config
from datetime import datetime

sessions = Blueprint('sessions', __name__)

@sessions.route('/')
def list_sessions():
    """List all sessions with filters"""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'active', type=str)
    
    query = Session.query
    
    if status_filter and status_filter != 'all':
        query = query.filter(Session.status == status_filter)
    
    sessions = query.order_by(Session.check_in_time.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get config helper for template
    from app.models import Config
    config_helper = Config()
    
    return render_template('sessions/list.html', 
                         sessions=sessions,
                         status_filter=status_filter,
                         config=config_helper)

@sessions.route('/checkin', methods=['GET', 'POST'])
def checkin():
    """Check-in a customer"""
    if request.method == 'POST':
        try:
            customer_id = request.form.get('customer_id', type=int)
            customer = Customer.query.get_or_404(customer_id)
            
            # Check if customer already has an active session
            active_session = customer.current_session
            if active_session:
                flash(f'{customer.full_name} already has an active session!', 'warning')
                return redirect(url_for('sessions.view_session', id=active_session.id))
            
            # Get current hourly rate
            hourly_rate = float(Config.get_value('hourly_rate', '5.00'))
            
            # Create new session
            session = Session(
                customer_id=customer.id,
                hourly_rate=hourly_rate,
                subscription_active=customer.has_active_subscription,
                notes=request.form.get('notes', '').strip()
            )
            
            db.session.add(session)
            db.session.commit()
            
            flash(f'{customer.full_name} checked in successfully!', 'success')
            return redirect(url_for('sessions.view_session', id=session.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error during check-in: {str(e)}', 'error')
    
    # Get recent customers for quick selection
    recent_customers = Customer.query.order_by(Customer.updated_at.desc()).limit(10).all()
    
    # Get config helper for template
    from app.models import Config
    config_helper = Config()
    
    return render_template('sessions/checkin.html', 
                         recent_customers=recent_customers,
                         config=config_helper)

@sessions.route('/<int:id>')
def view_session(id):
    """View session details"""
    session = Session.query.get_or_404(id)
    
    # Calculate current charges
    current_charges = session.calculate_charges()
    
    # Get orders for this session
    session_orders = session.orders.order_by('created_at').all()
    total_orders_amount = sum(order.total_amount for order in session_orders)
    
    # Get config helper for template
    from app.models import Config
    config_helper = Config()
    
    return render_template('sessions/view.html',
                         session=session,
                         current_charges=current_charges,
                         session_orders=session_orders,
                         total_orders_amount=total_orders_amount,
                         config=config_helper)

@sessions.route('/<int:id>/checkout', methods=['GET', 'POST'])
def checkout(id):
    """Check-out a customer"""
    session = Session.query.get_or_404(id)
    
    if session.status != 'active':
        flash('Session is not active!', 'error')
        return redirect(url_for('sessions.view_session', id=session.id))
    
    if request.method == 'POST':
        try:
            # Set check-out time
            session.check_out_time = datetime.utcnow()
            session.status = 'completed'
            
            # Calculate final charges (triggers will handle the calculations)
            session.total_hours = session.duration_hours
            session.time_charge = session.calculate_charges()
            session.updated_at = datetime.utcnow()
            
            # Get orders total
            orders_total = sum(order.total_amount for order in session.orders)
            total_amount = float(session.time_charge) + float(orders_total)
            
            # Record payment method if provided
            payment_method = request.form.get('payment_method', 'cash')
            notes = request.form.get('notes', '').strip()
            
            if notes:
                session.notes = f"{session.notes}\nCheckout: {notes}" if session.notes else f"Checkout: {notes}"
            
            db.session.commit()
            
            flash(f'Customer {session.customer.full_name} checked out successfully! Total: ${total_amount:.2f}', 'success')
            return redirect(url_for('sessions.view_session', id=session.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error during checkout: {str(e)}', 'error')
    
    # Calculate charges for checkout preview
    time_charges = session.calculate_charges()
    orders_total = sum(order.total_amount for order in session.orders)
    total_amount = float(time_charges) + float(orders_total)
    
    # Get config helper for template
    from app.models import Config
    config_helper = Config()
    
    return render_template('sessions/checkout.html',
                         session=session,
                         time_charges=time_charges,
                         orders_total=orders_total,
                         total_amount=total_amount,
                         config=config_helper)

@sessions.route('/<int:id>/add_time', methods=['POST'])
def add_time(id):
    """Manually add time to a session"""
    session = Session.query.get_or_404(id)
    
    try:
        additional_hours = float(request.form.get('hours', 0))
        reason = request.form.get('reason', '').strip()
        
        if additional_hours > 0:
            # Add time by adjusting check-in time
            from datetime import timedelta
            session.check_in_time = session.check_in_time - timedelta(hours=additional_hours)
            
            if reason:
                note = f"Added {additional_hours} hours: {reason}"
                session.notes = f"{session.notes}\n{note}" if session.notes else note
            
            db.session.commit()
            flash(f'Added {additional_hours} hours to session', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding time: {str(e)}', 'error')
    
    return redirect(url_for('sessions.view_session', id=session.id))

@sessions.route('/active')
def active_sessions():
    """Quick view of all active sessions"""
    active_sessions = Session.query.filter_by(status='active').order_by(
        Session.check_in_time.desc()
    ).all()
    
    # Get config helper for template
    from app.models import Config
    config_helper = Config()
    
    return render_template('sessions/active.html', 
                         sessions=active_sessions,
                         config=config_helper)
