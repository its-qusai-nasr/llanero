"""
Main routes for Llanero Library Management App
Dashboard and general pages
"""
from flask import Blueprint, render_template, flash, redirect, url_for
from app import db
from app.models import Customer, Session, Order, Product, Config
from sqlalchemy import func
from datetime import datetime, date

main = Blueprint('main', __name__)

@main.route('/')
def index():
    """Dashboard - Main landing page with overview"""
    
    # Quick stats
    total_customers = Customer.query.count()
    active_sessions = Session.query.filter_by(status='active').count()
    today_revenue = db.session.query(func.sum(Order.total_amount)).filter(
        func.date(Order.created_at) == date.today()
    ).scalar() or 0
    
    # Recent activity
    recent_checkins = Session.query.filter_by(status='active').order_by(
        Session.check_in_time.desc()
    ).limit(5).all()
    
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    
    # Low stock alerts
    low_stock_products = Product.query.filter(
        Product.current_stock <= Product.min_stock_alert,
        Product.is_active == True
    ).all()
    
    # Expiring items
    expiring_products = Product.query.filter(
        Product.expiry_date.isnot(None),
        Product.expiry_date <= func.date('now', '+7 days'),
        Product.current_stock > 0,
        Product.is_active == True
    ).all()
    
    return render_template('dashboard.html',
                         total_customers=total_customers,
                         active_sessions=active_sessions,
                         today_revenue=today_revenue,
                         recent_checkins=recent_checkins,
                         recent_orders=recent_orders,
                         low_stock_products=low_stock_products,
                         expiring_products=expiring_products)

@main.route('/search')
def search():
    """Global search page"""
    return render_template('search.html')

@main.route('/about')
def about():
    """About page with app information"""
    return render_template('about.html')
