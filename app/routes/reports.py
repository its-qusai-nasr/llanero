"""
Reporting and analytics routes
"""
from flask import Blueprint, render_template, request, jsonify
from app import db
from app.models import Customer, Session, Order, OrderItem, Product, Expense
from sqlalchemy import func, and_, or_
from datetime import datetime, date, timedelta
import calendar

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
            'revenue': float(revenue)
        })
    
    chart_data.reverse()  # Show oldest to newest
    
    return render_template('reports/dashboard.html', stats=stats, chart_data=chart_data)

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
                'date': current_date.strftime('%Y-%m-%d'),
                'period': current_date.strftime('%b %d'),
                'revenue': float(revenue)
            })
            current_date += timedelta(days=1)
    
    elif period == 'weekly':
        current_date = start_date
        while current_date <= end_date:
            week_end = min(current_date + timedelta(days=6), end_date)
            revenue = get_period_revenue(current_date, week_end)
            revenue_data.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'period': f"{current_date.strftime('%b %d')} - {week_end.strftime('%b %d')}",
                'revenue': float(revenue)
            })
            current_date += timedelta(days=7)
    
    elif period == 'monthly':
        year = start_date.year
        month = start_date.month
        while date(year, month, 1) <= end_date:
            revenue = get_monthly_revenue(year, month)
            revenue_data.append({
                'date': f"{year}-{month:02d}-01",
                'period': f"{calendar.month_name[month]} {year}",
                'revenue': float(revenue)
            })
            month += 1
            if month > 12:
                month = 1
                year += 1
    
    total_revenue = sum(item['revenue'] for item in revenue_data)
    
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
                         product_revenue=product_revenue)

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
    gross_profit = float(total_revenue) - float(cost_of_goods)
    net_profit = gross_profit - float(total_expenses)
    
    # Profit margins
    gross_margin = (gross_profit / float(total_revenue) * 100) if total_revenue > 0 else 0
    net_margin = (net_profit / float(total_revenue) * 100) if total_revenue > 0 else 0
    
    return render_template('reports/profit.html',
                         total_revenue=total_revenue,
                         total_expenses=total_expenses,
                         cost_of_goods=cost_of_goods,
                         gross_profit=gross_profit,
                         net_profit=net_profit,
                         gross_margin=gross_margin,
                         net_margin=net_margin,
                         start_date=start_date,
                         end_date=end_date)

@reports.route('/customers')
def customer_reports():
    """Customer analytics and reports"""
    # Top customers by spending
    top_customers_spending = db.session.query(
        Customer, func.sum(Order.total_amount).label('total_spent')
    ).join(Order).group_by(Customer.id).order_by(
        func.sum(Order.total_amount).desc()
    ).limit(10).all()
    
    # Top customers by hours
    top_customers_hours = db.session.query(
        Customer, func.sum(Session.total_hours).label('total_hours')
    ).join(Session).filter(Session.total_hours.isnot(None)).group_by(Customer.id).order_by(
        func.sum(Session.total_hours).desc()
    ).limit(10).all()
    
    # Customer activity by subscription type
    subscription_stats = db.session.query(
        Customer.subscription_status,
        func.count(Customer.id).label('count'),
        func.sum(Customer.total_spent).label('total_spent')
    ).group_by(Customer.subscription_status).all()
    
    return render_template('reports/customers.html',
                         top_customers_spending=top_customers_spending,
                         top_customers_hours=top_customers_hours,
                         subscription_stats=subscription_stats)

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
            'revenue': float(revenue or 0)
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
