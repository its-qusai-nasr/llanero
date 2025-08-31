"""
Llanero Library Management App Factory
Creates and configures the Flask application
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import config

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()

def create_app(config_name='default'):
    """
    Application factory pattern
    Creates Flask app with specified configuration
    """
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    
    # Register blueprints
    from app.routes import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.routes.customers import customers as customers_blueprint
    app.register_blueprint(customers_blueprint, url_prefix='/customers')
    
    from app.routes.sessions import sessions as sessions_blueprint
    app.register_blueprint(sessions_blueprint, url_prefix='/sessions')
    
    from app.routes.orders import orders as orders_blueprint
    app.register_blueprint(orders_blueprint, url_prefix='/orders')
    
    from app.routes.reports import reports as reports_blueprint
    app.register_blueprint(reports_blueprint, url_prefix='/reports')
    
    from app.routes.config import config as config_blueprint
    app.register_blueprint(config_blueprint, url_prefix='/config')
    
    # Context processors for templates
    @app.context_processor
    def inject_config():
        """Make configuration available in templates"""
        from app.models import Config
        return {
            'LIBRARY_NAME': app.config['LIBRARY_NAME'],
            'CURRENCY_SYMBOL': app.config['DEFAULT_CURRENCY_SYMBOL'],
            'Config': Config
        }
    
    # Custom filters for templates
    @app.template_filter('currency')
    def currency_filter(amount):
        """Format amount as currency"""
        symbol = app.config['DEFAULT_CURRENCY_SYMBOL']
        try:
            # Convert to float if it's a string
            amount = float(amount)
            return f"{symbol}{amount:.2f}"
        except (ValueError, TypeError):
            return f"{symbol}0.00"
    
    @app.template_filter('json')
    def json_filter(obj):
        """Convert object to JSON for JavaScript"""
        import json
        try:
            return json.dumps(obj)
        except (TypeError, ValueError):
            return '[]'
    
    @app.template_filter('datetime')
    def datetime_filter(dt, format='%Y-%m-%d %H:%M'):
        """Format datetime"""
        if dt is None:
            return "Never"
        return dt.strftime(format)
    
    @app.template_filter('timeago')
    def timeago_filter(dt):
        """Convert datetime to relative time (e.g., '2 hours ago')"""
        if dt is None:
            return "Never"
        from datetime import datetime
        now = datetime.now()
        diff = now - dt
        
        if diff.days > 0:
            return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "Just now"
    
    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        from flask import render_template
        return render_template('errors/404.html', error_code=404), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        from flask import render_template
        db.session.rollback()
        return render_template('errors/500.html', error_code=500), 500
    
    return app
