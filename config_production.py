"""
Production configuration for Llanero Library Management App
Optimized for Windows deployment
"""
import os
import logging
from config import ProductionConfig as BaseProductionConfig

class WindowsProductionConfig(BaseProductionConfig):
    """Windows-specific production configuration"""
    
    # Override database path for Windows
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///C:/llanero/instance/llanero.db'
    
    # Windows-specific paths
    LOG_FILE_PATH = os.environ.get('LOG_PATH') or 'C:/llanero/logs'
    BACKUP_PATH = os.environ.get('BACKUP_PATH') or 'C:/llanero/backups'
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'C:/llanero/uploads'
    
    # Performance optimizations for Windows
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'pool_recycle': 3600,
        'pool_pre_ping': True,
        'connect_args': {
            'check_same_thread': False,  # For SQLite
            'timeout': 30
        }
    }
    
    # Session configuration
    SESSION_TYPE = 'filesystem'
    SESSION_FILE_DIR = 'C:/llanero/sessions'
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours
    
    # Security headers
    SECURITY_HEADERS = {
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'SAMEORIGIN',
        'X-XSS-Protection': '1; mode=block',
        'Referrer-Policy': 'strict-origin-when-cross-origin'
    }
    
    # Rate limiting
    RATELIMIT_ENABLED = True
    RATELIMIT_STORAGE_URL = 'redis://localhost:6379' if os.environ.get('REDIS_URL') else 'memory://'
    RATELIMIT_DEFAULT = '100 per hour'
    RATELIMIT_HEADERS_ENABLED = True
    
    # Caching
    CACHE_TYPE = 'redis' if os.environ.get('REDIS_URL') else 'simple'
    CACHE_REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    CACHE_DEFAULT_TIMEOUT = 300
    
    # Monitoring and health checks
    HEALTH_CHECK_PATH = '/health'
    METRICS_ENABLED = True
    METRICS_PATH = '/metrics'
    
    # Windows Service configuration
    SERVICE_NAME = 'LlaneroLibrary'
    SERVICE_DISPLAY_NAME = 'Llanero Library Management'
    SERVICE_DESCRIPTION = 'Library Management System for tracking customers, sessions, and sales'
    
    @classmethod
    def init_app(cls, app):
        """Initialize app with Windows production settings"""
        BaseProductionConfig.init_app(app)
        
        # Ensure directories exist
        for path in [cls.LOG_FILE_PATH, cls.BACKUP_PATH, cls.UPLOAD_FOLDER, cls.SESSION_FILE_DIR]:
            os.makedirs(path, exist_ok=True)
        
        # Configure Windows-specific logging
        if not app.debug:
            # File handler with rotation
            from logging.handlers import RotatingFileHandler
            file_handler = RotatingFileHandler(
                os.path.join(cls.LOG_FILE_PATH, 'llanero.log'),
                maxBytes=10485760,  # 10MB
                backupCount=10
            )
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
            ))
            file_handler.setLevel(logging.INFO)
            app.logger.addHandler(file_handler)
            
            # Windows Event Log handler (optional)
            try:
                import win32evtlog
                import win32evtlogutil
                win_handler = logging.handlers.NTEventLogHandler(cls.SERVICE_NAME)
                win_handler.setLevel(logging.WARNING)
                app.logger.addHandler(win_handler)
            except ImportError:
                pass
        
        # Set security headers
        @app.after_request
        def set_security_headers(response):
            for header, value in cls.SECURITY_HEADERS.items():
                response.headers[header] = value
            return response
        
        # Add custom error pages
        @app.errorhandler(404)
        def not_found_error(error):
            return app.send_static_file('errors/404.html'), 404
        
        @app.errorhandler(500)
        def internal_error(error):
            app.logger.error(f'Server Error: {error}')
            return app.send_static_file('errors/500.html'), 500

# Use this configuration for Windows production deployment
ProductionConfig = WindowsProductionConfig