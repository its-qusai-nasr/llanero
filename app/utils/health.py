"""
Health check utilities for monitoring application status.
"""

import os
import time
from datetime import datetime
from flask import Blueprint, jsonify, current_app
from sqlalchemy.exc import SQLAlchemyError
from app.models import db, Config


health_bp = Blueprint('health', __name__)


@health_bp.route('/health')
def health_check():
    """Comprehensive health check endpoint."""
    start_time = time.time()
    status = {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0',
        'environment': os.getenv('FLASK_ENV', 'development'),
        'checks': {}
    }
    
    # Database connectivity check
    try:
        # Simple query to test database
        Config.query.first()
        status['checks']['database'] = {
            'status': 'healthy',
            'response_time_ms': round((time.time() - db_start) * 1000, 2)
        }
    except SQLAlchemyError as e:
        status['status'] = 'unhealthy'
        status['checks']['database'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
    except Exception as e:
        status['status'] = 'unhealthy'
        status['checks']['database'] = {
            'status': 'unhealthy',
            'error': f'Unexpected error: {str(e)}'
        }
    
    # File system checks
    try:
        # Check if logs directory is writable
        logs_dir = 'logs'
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        
        test_file = os.path.join(logs_dir, 'health_check.tmp')
        with open(test_file, 'w') as f:
            f.write('health check')
        os.remove(test_file)
        
        status['checks']['filesystem'] = {'status': 'healthy'}
    except Exception as e:
        status['status'] = 'unhealthy'
        status['checks']['filesystem'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
    
    # Memory usage check (basic)
    try:
        import psutil
        memory = psutil.virtual_memory()
        status['checks']['memory'] = {
            'status': 'healthy' if memory.percent < 90 else 'warning',
            'usage_percent': memory.percent,
            'available_mb': round(memory.available / 1024 / 1024, 2)
        }
    except ImportError:
        # psutil not available, skip memory check
        pass
    except Exception as e:
        status['checks']['memory'] = {
            'status': 'warning',
            'error': str(e)
        }
    
    # Configuration check
    try:
        required_configs = ['hourly_rate', 'weekly_subscription_rate', 'monthly_subscription_rate']
        missing_configs = []
        
        for config_key in required_configs:
            if not Config.get_value(config_key):
                missing_configs.append(config_key)
        
        if missing_configs:
            status['checks']['configuration'] = {
                'status': 'warning',
                'missing_configs': missing_configs
            }
        else:
            status['checks']['configuration'] = {'status': 'healthy'}
            
    except Exception as e:
        status['checks']['configuration'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
    
    # Overall response time
    total_time = round((time.time() - start_time) * 1000, 2)
    status['response_time_ms'] = total_time
    
    # Determine HTTP status code
    if status['status'] == 'healthy':
        return jsonify(status), 200
    else:
        return jsonify(status), 503


@health_bp.route('/health/ready')
def readiness_check():
    """Readiness check for Kubernetes/container orchestration."""
    try:
        # Check database connectivity
        db.session.execute('SELECT 1')
        
        # Check required configuration exists
        if not Config.get_value('hourly_rate'):
            return jsonify({
                'status': 'not_ready',
                'reason': 'Configuration not initialized'
            }), 503
        
        return jsonify({'status': 'ready'}), 200
        
    except Exception as e:
        return jsonify({
            'status': 'not_ready',
            'reason': str(e)
        }), 503


@health_bp.route('/health/live')
def liveness_check():
    """Liveness check for Kubernetes/container orchestration."""
    return jsonify({
        'status': 'alive',
        'timestamp': datetime.utcnow().isoformat()
    }), 200


@health_bp.route('/metrics')
def metrics():
    """Basic metrics endpoint for monitoring."""
    try:
        from app.models import Customer, Product, Session, Order
        
        # Count basic entities
        metrics_data = {
            'customers_total': Customer.query.count(),
            'products_total': Product.query.count(),
            'active_sessions': Session.query.filter_by(checkout_time=None).count(),
            'orders_today': Order.query.filter(
                db.func.date(Order.created_at) == datetime.utcnow().date()
            ).count(),
            'database_size_mb': get_database_size(),
            'uptime_seconds': get_uptime()
        }
        
        return jsonify(metrics_data), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to collect metrics',
            'details': str(e)
        }), 500


def get_database_size():
    """Get database file size in MB."""
    try:
        db_path = current_app.config.get('SQLALCHEMY_DATABASE_URI', '')
        if db_path.startswith('sqlite:///'):
            file_path = db_path.replace('sqlite:///', '')
            if os.path.exists(file_path):
                size_bytes = os.path.getsize(file_path)
                return round(size_bytes / 1024 / 1024, 2)
    except Exception:
        pass
    return 0


def get_uptime():
    """Get application uptime in seconds."""
    try:
        # This is a simple implementation
        # In production, you might want to store start time in a file or database
        with open('/tmp/llanero_start_time', 'r') as f:
            start_time = float(f.read().strip())
            return round(time.time() - start_time, 2)
    except Exception:
        # If file doesn't exist, assume app just started
        with open('/tmp/llanero_start_time', 'w') as f:
            f.write(str(time.time()))
        return 0
