"""
Session management routes (check-in/check-out)
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from app import db
from app.models import Customer, Session, Config
from datetime import datetime
from decimal import Decimal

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
    
    return render_template('sessions/list.html', 
                         sessions=sessions,
                         status_filter=status_filter,
                         config=Config)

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
            hourly_rate = Decimal(str(Config.get_value('hourly_rate', '5.00')))
            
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
    
    # Check if a specific customer was requested (e.g., from "Add & Check-in")
    selected_customer_id = request.args.get('customer_id', type=int)
    selected_customer = None
    if selected_customer_id:
        selected_customer = Customer.query.get(selected_customer_id)
    
    return render_template('sessions/checkin.html', 
                         recent_customers=recent_customers,
                         selected_customer=selected_customer,
                         config=Config)

@sessions.route('/<int:id>')
def view_session(id):
    """View session details"""
    session = Session.query.get_or_404(id)
    
    # Calculate current charges
    current_charges = session.calculate_charges()
    
    # Get items for this session
    session_items = session.items.order_by('created_at').all()
    total_items_amount = session.items_total
    
    return render_template('sessions/view.html',
                         session=session,
                         current_charges=current_charges,
                         session_items=session_items,
                         total_items_amount=total_items_amount,
                         config=Config)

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
            
            # Calculate final charges
            session.total_hours = session.duration_hours
            session.time_charge = session.calculate_charges()
            
            # Calculate unified total amount (time + items)
            items_total = session.items_total
            subtotal = Decimal(str(session.time_charge)) + Decimal(str(items_total))
            
            # Apply discount if provided
            discount_amount = Decimal(str(request.form.get('discount_amount', 0) or 0))
            session.total_amount = max(Decimal('0'), subtotal - discount_amount)
            session.discount_amount = discount_amount  # Store discount for record keeping
            
            # Record unified payment details
            session.payment_method = request.form.get('payment_method', 'cash')
            session.payment_status = 'paid'
            session.updated_at = datetime.utcnow()
            
            # Items are automatically paid with the session (no separate tracking needed)
            
            # Update customer's total spent (convert types for compatibility)
            session.customer.total_spent += Decimal(str(session.total_amount))
            session.customer.total_hours += Decimal(str(session.total_hours))
            session.customer.updated_at = datetime.utcnow()
            
            # Add checkout notes if provided
            checkout_notes = request.form.get('notes', '').strip()
            if checkout_notes:
                session.notes = f"{session.notes}\nCheckout: {checkout_notes}" if session.notes else f"Checkout: {checkout_notes}"
            
            db.session.commit()
            
            currency_symbol = Config.get_value('currency_symbol', '$')
            flash(f'Customer {session.customer.full_name} checked out successfully! Total: {currency_symbol}{session.total_amount:.2f}', 'success')
            return redirect(url_for('sessions.view_session', id=session.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error during checkout: {str(e)}', 'error')
    
    # Calculate unified charges for checkout preview  
    time_charges = session.calculate_charges()
    items_total = session.items_total
    total_amount = Decimal(str(time_charges)) + Decimal(str(items_total))
    
    return render_template('sessions/checkout.html',
                         session=session,
                         time_charges=time_charges,
                         items_total=items_total,
                         total_amount=total_amount,
                         config=Config)

@sessions.route('/<int:id>/add_time', methods=['GET', 'POST'])
def add_time(id):
    """Manually add time to a session"""
    session = Session.query.get_or_404(id)
    
    if request.method == 'GET':
        # Show the add time form
        return render_template('sessions/add_time.html', session=session, config=Config)
    
    # Handle POST request
    try:
        additional_hours = round(float(request.form.get('hours', 0)), 1)  # Round to 1 decimal place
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
        else:
            flash('Please enter a valid amount of hours to add', 'warning')
        
    except ValueError:
        flash('Invalid hours format. Please enter a valid number.', 'error')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding time: {str(e)}', 'error')
    
    return redirect(url_for('sessions.view_session', id=session.id))

@sessions.route('/active')
def active_sessions():
    """Quick view of all active sessions"""
    active_sessions = Session.query.filter(
        Session.status.in_(['active', 'paused'])
    ).order_by(Session.check_in_time.desc()).all()
    
    return render_template('sessions/active.html', 
                         sessions=active_sessions,
                         config=Config)

@sessions.route('/<int:id>/pause', methods=['POST'])
def pause_session(id):
    """Pause an active session"""
    session = Session.query.get_or_404(id)
    
    if session.status != 'active':
        return jsonify({'success': False, 'error': 'Session is not active'}), 400
    
    try:
        session.status = 'paused'
        session.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Session paused successfully',
            'status': 'paused'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@sessions.route('/<int:id>/resume', methods=['POST'])
def resume_session(id):
    """Resume a paused session"""
    session = Session.query.get_or_404(id)
    
    if session.status != 'paused':
        return jsonify({'success': False, 'error': 'Session is not paused'}), 400
    
    try:
        session.status = 'active'
        session.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Session resumed successfully',
            'status': 'active'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500
