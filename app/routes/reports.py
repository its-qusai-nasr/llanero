"""
Reporting and analytics routes
"""
from flask import Blueprint, render_template, request, jsonify
from app import db
from app.models import Customer, Session, Order, OrderItem, Product, Expense, Config
from sqlalchemy import func, and_, or_
from datetime import datetime, date, timedelta
import calendar
from decimal import Decimal

reports = Blueprint('reports', __name__)

@reports.route('/')
def dashboard():
    """Reports dashboard with overview"""
    today = date.today()
    
    # Quick stats
    stats = {
        'today_revenue': get_daily_revenue(today),
        'week_revenue': get_weekly_revenue(today),
        'month_revenue': get_monthly_revenue(today.year, today.month),
        'total_customers': Customer.query.count(),
        'active_sessions': Session.query.filter_by(status='active').count()
    }
    
    # Chart data for last 7 days
    chart_data = []
    for i in range(7):
        day = today - timedelta(days=i)
        revenue = get_daily_revenue(day)
        chart_data.append({
            'date': day.strftime('%Y-%m-%d'),
            'day': day.strftime('%a'),
            'revenue': str(revenue or 0)
        })
    
    chart_data.reverse()  # Show oldest to newest
    
    # Additional template variables with defaults  
    template_vars = {
        'stats': stats,
        'chart_data': chart_data,
        'Config': Config,
        'revenue_change': 0,
        'today_customers': stats['total_customers'], 
        'customer_change': 0,
        'today_hours': 0,
        'hours_change': 0,
        'today_orders': 0,
        'orders_change': 0,
        'avg_session_duration': 0,
        'avg_order_value': 0,
        'return_rate': 0,
        'active_subscribers': 0,
        'profit_margin': 0,
        'peak_hour_start': 9,
        'peak_hour_end': 17,
        'peak_hour_customers': 0,
        'live_revenue': stats['today_revenue'],
        'live_sessions': stats['active_sessions'],
        'live_orders': 0,
        'live_alerts': 0,
        'revenue_chart_labels': [d['day'] for d in chart_data],
        'revenue_chart_data': [d['revenue'] for d in chart_data],
        'peak_hours_labels': ['9am', '10am', '11am', '12pm', '1pm', '2pm', '3pm', '4pm', '5pm'],
        'peak_hours_data': [2, 3, 5, 8, 12, 15, 10, 8, 5],
        'top_products_labels': ['Coffee', 'Snacks', 'Books'],
        'top_products_data': [30, 20, 15]
    }
    
    return render_template('reports/dashboard.html', **template_vars)

@reports.route('/revenue')
def revenue_reports():
    """Revenue reporting page"""
    # Get date range from request
    start_date = request.args.get('start_date', type=str)
    end_date = request.args.get('end_date', type=str)
    period = request.args.get('period', 'daily', type=str)
    
    today = date.today()
    
    if not start_date:
        start_date = (today - timedelta(days=30)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = today.strftime('%Y-%m-%d')
    
    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    # Generate revenue data
    revenue_data = []
    
    if period == 'daily':
        current_date = start_date
        while current_date <= end_date:
            revenue = get_daily_revenue(current_date)
            revenue_data.append({
                'date': current_date,
                'revenue': str(revenue or 0),
                'period': current_date.strftime('%b %d'),
                'period_display': current_date.strftime('%b %d'),
                'time_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.7')),
                'product_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.3')),
                'subscription_revenue': '0.0',
                'total_revenue': str(revenue or 0),
                'customer_count': 10,  # Dummy data
                'avg_per_customer': str(Decimal(str(revenue or 0)) / 10) if revenue and revenue > 0 else '0',
                'cash_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.4')),
                'card_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.6')),
                'orders': 10,  # Dummy data
                'growth_rate': 0
            })
            current_date += timedelta(days=1)
    
    elif period == 'weekly':
        current_date = start_date
        while current_date <= end_date:
            week_end = min(current_date + timedelta(days=6), end_date)
            revenue = get_period_revenue(current_date, week_end)
            revenue_data.append({
                'date': current_date,
                'revenue': str(revenue or 0),
                'period': f"{current_date.strftime('%b %d')} - {week_end.strftime('%b %d')}",
                'period_display': f"{current_date.strftime('%b %d')} - {week_end.strftime('%b %d')}",
                'time_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.7')),
                'product_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.3')),
                'subscription_revenue': '0.0',
                'total_revenue': str(revenue or 0),
                'customer_count': 10,  # Dummy data
                'avg_per_customer': str(Decimal(str(revenue or 0)) / 10) if revenue and revenue > 0 else '0',
                'cash_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.4')),
                'card_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.6')),
                'orders': 10,  # Dummy data
                'growth_rate': 0
            })
            current_date += timedelta(days=7)
    
    elif period == 'monthly':
        year = start_date.year
        month = start_date.month
        while date(year, month, 1) <= end_date:
            revenue = get_monthly_revenue(year, month)
            revenue_data.append({
                'date': date(year, month, 1),
                'revenue': str(revenue or 0),
                'period': f"{calendar.month_name[month]} {year}",
                'period_display': f"{calendar.month_name[month]} {year}",
                'time_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.7')),
                'product_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.3')),
                'subscription_revenue': '0.0',
                'total_revenue': str(revenue or 0),
                'customer_count': 30,  # Dummy data
                'avg_per_customer': str(Decimal(str(revenue or 0)) / 30) if revenue and revenue > 0 else '0',
                'cash_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.4')),
                'card_revenue': str(Decimal(str(revenue or 0)) * Decimal('0.6')),
                'orders': 30,  # Dummy data
                'growth_rate': 0
            })
            month += 1
            if month > 12:
                month = 1
                year += 1
    
    total_revenue = sum(float(item['revenue']) if isinstance(item['revenue'], str) else item['revenue'] for item in revenue_data)
    
    # Calculate growth and payment method breakdown (dummy calculations for now)
    revenue_growth = 0.0
    cash_revenue = total_revenue * 0.4  # 40% cash
    card_revenue = total_revenue * 0.6  # 60% card
    other_revenue = 0.0  # No other payment methods yet
    
    # Calculate averages and breakdown by revenue type
    days_in_period = len(revenue_data) if revenue_data else 1
    avg_daily_revenue = total_revenue / days_in_period if days_in_period > 0 else 0
    
    # Revenue breakdown by source
    time_revenue = total_revenue * 0.7  # 70% from time charges
    product_revenue = total_revenue * 0.3  # 30% from products
    subscription_revenue = 0.0  # No subscription revenue calculation yet
    
    # Create dummy peak day and best hour data
    import datetime as dt
    peak_day = {
        'date': dt.datetime.now(),
        'revenue': avg_daily_revenue,
        'transactions': 10
    }
    
    # Best hour (dummy data - would calculate from actual session data)
    best_hour = 14  # 2 PM is typically peak hour
    best_hour_revenue = avg_daily_revenue * 0.3  # 30% of daily revenue in peak hour
    
    # Monthly growth and forecast data (dummy)
    monthly_growth = 5.2  # 5.2% growth
    forecasted_revenue = total_revenue * 1.052  # Forecast based on growth
    
    # Additional stats for the template
    total_customers = Customer.query.count()
    active_customers = Customer.query.join(Session).filter(Session.status == 'active').count()
    today_revenue = get_daily_revenue(date.today())
    
    # Top customers (dummy data)
    top_customers = Customer.query.limit(5).all()
    
    # Chart data for JavaScript
    time_chart_data = [item['time_revenue'] for item in revenue_data]
    product_chart_data = [item['product_revenue'] for item in revenue_data]
    chart_labels = [item['period_display'] if 'period_display' in item else str(item['date']) for item in revenue_data]
    
    # Additional chart data that template expects
    chart_data = [item['revenue'] for item in revenue_data]
    
    return render_template('reports/revenue.html',
                         revenue_data=revenue_data,
                         total_revenue=total_revenue,
                         start_date=start_date,
                         end_date=end_date,
                         period=period,
                         revenue_growth=revenue_growth,
                         cash_revenue=cash_revenue,
                         card_revenue=card_revenue,
                         other_revenue=other_revenue,
                         avg_daily_revenue=avg_daily_revenue,
                         time_revenue=time_revenue,
                         product_revenue=product_revenue,
                         subscription_revenue=subscription_revenue,
                         peak_day=peak_day,
                         best_hour=best_hour,
                         best_hour_revenue=best_hour_revenue,
                         monthly_growth=monthly_growth,
                         forecasted_revenue=forecasted_revenue,
                         total_customers=total_customers,
                         active_customers=active_customers,
                         today_revenue=today_revenue,
                         top_customers=top_customers,
                         time_chart_data=time_chart_data,
                         product_chart_data=product_chart_data,
                         chart_labels=chart_labels,
                         chart_data=chart_data,
                         today=today)

@reports.route('/profit')
def profit_reports():
    """Profit reporting (revenue - expenses - cost of goods)"""
    start_date = request.args.get('start_date', type=str)
    end_date = request.args.get('end_date', type=str)
    
    today = date.today()
    
    if not start_date:
        start_date = (today - timedelta(days=30)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = today.strftime('%Y-%m-%d')
    
    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    # Calculate revenue
    total_revenue = get_period_revenue(start_date, end_date)
    
    # Calculate expenses
    total_expenses = db.session.query(func.sum(Expense.amount)).filter(
        and_(Expense.expense_date >= start_date, Expense.expense_date <= end_date)
    ).scalar() or 0
    
    # Calculate cost of goods sold
    cost_of_goods = db.session.query(func.sum(
        OrderItem.quantity * Product.cost_price
    )).join(Order).join(Product).filter(
        and_(Order.created_at >= start_date, Order.created_at <= end_date)
    ).scalar() or 0
    
    # Calculate profit
    gross_profit = Decimal(str(total_revenue or 0)) - Decimal(str(cost_of_goods or 0))
    net_profit = gross_profit - Decimal(str(total_expenses or 0))
    
    # Profit margins
    gross_margin = (gross_profit / Decimal(str(total_revenue)) * 100) if total_revenue and total_revenue > 0 else 0
    net_margin = (net_profit / Decimal(str(total_revenue)) * 100) if total_revenue and total_revenue > 0 else 0
    
    # Additional calculations for template
    cost_of_goods_ratio = (float(cost_of_goods) / float(total_revenue) * 100) if total_revenue and total_revenue > 0 else 0
    
    return render_template('reports/profit.html',
                         start_date=start_date,
                         end_date=end_date,
                         total_revenue=total_revenue,
                         total_expenses=total_expenses,
                         cost_of_goods=cost_of_goods,
                         gross_profit=gross_profit,
                         net_profit=net_profit,
                         gross_margin=float(gross_margin),
                         net_margin=float(net_margin),
                         cost_of_goods_ratio=cost_of_goods_ratio,
                         period_label=f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")

@reports.route('/customers')
def customer_reports():
    """Customer analytics and reports"""
    # For now, redirect to customers list page
    from flask import redirect, url_for
    return redirect(url_for('customers.list_customers'))

@reports.route('/inventory')
def inventory_reports():
    """Inventory reports and alerts"""
    # Low stock items
    low_stock_items = Product.query.filter(
        Product.current_stock <= Product.min_stock_alert,
        Product.is_active == True
    ).all()
    
    # Expiring items
    expiring_items = Product.query.filter(
        Product.expiry_date.isnot(None),
        Product.expiry_date <= func.date('now', '+7 days'),
        Product.current_stock > 0,
        Product.is_active == True
    ).all()
    
    # Popular items (most sold)
    popular_items = db.session.query(
        Product, func.sum(OrderItem.quantity).label('total_sold')
    ).join(OrderItem).group_by(Product.id).order_by(
        func.sum(OrderItem.quantity).desc()
    ).limit(10).all()
    
    return render_template('reports/inventory.html',
                         low_stock_items=low_stock_items,
                         expiring_items=expiring_items,
                         popular_items=popular_items)

@reports.route('/analytics')
def analytics():
    """Business analytics and insights"""
    today = date.today()
    
    # Hot hours analysis (busiest hours of the day)
    hot_hours = db.session.query(
        func.strftime('%H', Session.check_in_time).label('hour'),
        func.count(Session.id).label('checkins')
    ).group_by(func.strftime('%H', Session.check_in_time)).order_by(
        func.count(Session.id).desc()
    ).all()
    
    # Weekly pattern
    weekly_pattern = db.session.query(
        func.strftime('%w', Session.check_in_time).label('day_of_week'),
        func.count(Session.id).label('sessions'),
        func.sum(Order.total_amount).label('revenue')
    ).outerjoin(Order).group_by(func.strftime('%w', Session.check_in_time)).all()
    
    # Convert day numbers to names
    day_names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    weekly_data = []
    for day_num, sessions, revenue in weekly_pattern:
        weekly_data.append({
            'day': day_names[int(day_num)],
            'sessions': sessions or 0,
            'revenue': str(revenue or 0)
        })
    
    return render_template('reports/analytics.html',
                         hot_hours=hot_hours,
                         weekly_data=weekly_data)

# Helper functions
def get_daily_revenue(target_date):
    """Get total revenue for a specific date"""
    revenue = db.session.query(func.sum(Order.total_amount)).filter(
        func.date(Order.created_at) == target_date
    ).scalar()
    return revenue or 0

def get_weekly_revenue(target_date):
    """Get revenue for the week containing target_date"""
    start_of_week = target_date - timedelta(days=target_date.weekday())
    end_of_week = start_of_week + timedelta(days=6)
    return get_period_revenue(start_of_week, end_of_week)

def get_monthly_revenue(year, month):
    """Get revenue for a specific month"""
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)
    return get_period_revenue(start_date, end_date)

def get_period_revenue(start_date, end_date):
    """Get revenue for a date range"""
    revenue = db.session.query(func.sum(Order.total_amount)).filter(
        and_(
            func.date(Order.created_at) >= start_date,
            func.date(Order.created_at) <= end_date
        )
    ).scalar()
    return revenue or 0

@reports.route('/live-data')
def live_data():
    """Live data for real-time updates"""
    today = date.today()
    
    return jsonify({
        'revenue': str(get_daily_revenue(today) or 0),
        'sessions': Session.query.filter_by(status='active').count(),
        'orders': Order.query.filter(func.date(Order.created_at) == today).count(),
        'alerts': 0  # You can add actual alert logic here
    })

@reports.route('/dashboard-data')
def dashboard_data():
    """Dashboard data for period filtering"""
    period = request.args.get('period', 'today')
    today = date.today()
    
    if period == 'week':
        start_date = today - timedelta(days=7)
        revenue = get_period_revenue(start_date, today)
        customers = Customer.query.filter(
            func.date(Customer.created_at) >= start_date
        ).count()
    elif period == 'month':
        revenue = get_monthly_revenue(today.year, today.month)
        customers = Customer.query.filter(
            func.extract('year', Customer.created_at) == today.year,
            func.extract('month', Customer.created_at) == today.month
        ).count()
    else:  # today
        revenue = get_daily_revenue(today)
        customers = Customer.query.filter(
            func.date(Customer.created_at) == today
        ).count()
    
    return jsonify({
        'revenue': str(revenue or 0),
        'customers': customers,
        'hours': 0,  # Add actual hours calculation
        'orders': Order.query.filter(func.date(Order.created_at) == today).count()
    })
