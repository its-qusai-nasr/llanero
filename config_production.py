"""
Production configuration for Llanero Library Management System.
Optimized for deployment on Railway, Render, or Docker.
"""

import os
from datetime import timedelta


class ProductionConfig:
    """Production configuration class."""
    
    # Basic Flask configuration
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY') or os.urandom(32)
    FLASK_ENV = 'production'
    DEBUG = False
    TESTING = False
    
    # Database configuration
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if DATABASE_URL:
        # Handle PostgreSQL URLs from some providers
        if DATABASE_URL.startswith('postgres://'):
            DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    else:
        # Fallback to SQLite for development/testing
        SQLALCHEMY_DATABASE_URI = 'sqlite:///instance/llanero_production.db'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'connect_args': {'check_same_thread': False} if 'sqlite' in SQLALCHEMY_DATABASE_URI else {}
    }
    
    # Security configuration
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600  # 1 hour
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    
    # Application configuration
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max file size
    UPLOAD_FOLDER = '/tmp/uploads'
    
    # Logging configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
    
    # Cache configuration (if using Redis)
    CACHE_TYPE = 'redis' if os.environ.get('REDIS_URL') else 'simple'
    CACHE_REDIS_URL = os.environ.get('REDIS_URL')
    CACHE_DEFAULT_TIMEOUT = 300
    
    # Mail configuration (for notifications)
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')
    
    # Rate limiting
    RATELIMIT_STORAGE_URL = os.environ.get('REDIS_URL') or 'memory://'
    RATELIMIT_DEFAULT = "100 per hour"
    
    # Business configuration
    LIBRARY_NAME = os.environ.get('LIBRARY_NAME', 'Llanero Library')
    CURRENCY_SYMBOL = os.environ.get('CURRENCY_SYMBOL', 'SYP')
    TIMEZONE = os.environ.get('TIMEZONE', 'Asia/Damascus')
    
    # Feature flags
    ENABLE_ANALYTICS = os.environ.get('ENABLE_ANALYTICS', 'true').lower() in ['true', 'on', '1']
    ENABLE_EXPORT = os.environ.get('ENABLE_EXPORT', 'true').lower() in ['true', 'on', '1']
    ENABLE_NOTIFICATIONS = os.environ.get('ENABLE_NOTIFICATIONS', 'false').lower() in ['true', 'on', '1']
    
    # Monitoring and health checks
    HEALTH_CHECK_PATH = '/health'
    METRICS_PATH = '/metrics'
    
    # External services
    BACKUP_PROVIDER = os.environ.get('BACKUP_PROVIDER')  # 's3', 'gcs', etc.
    BACKUP_SCHEDULE = os.environ.get('BACKUP_SCHEDULE', '0 2 * * *')  # Daily at 2 AM
    
    # Performance settings
    TEMPLATES_AUTO_RELOAD = False
    SEND_FILE_MAX_AGE_DEFAULT = timedelta(hours=1)
    
    @staticmethod
    def init_app(app):
        """Initialize application with production configuration."""
        import logging
        from logging.handlers import RotatingFileHandler
        
        # Set up logging
        if not app.debug:
            # File logging
            if not os.path.exists('logs'):
                os.mkdir('logs')
            
            file_handler = RotatingFileHandler(
                'logs/llanero.log',
                maxBytes=10240000,  # 10MB
                backupCount=10
            )
            file_handler.setFormatter(logging.Formatter(
                ProductionConfig.LOG_FORMAT
            ))
            file_handler.setLevel(getattr(logging, ProductionConfig.LOG_LEVEL))
            app.logger.addHandler(file_handler)
            
            app.logger.setLevel(getattr(logging, ProductionConfig.LOG_LEVEL))
            app.logger.info('Llanero Library Management System startup')


class DockerConfig(ProductionConfig):
    """Configuration for Docker deployment."""
    
    # Docker-specific overrides
    SQLALCHEMY_DATABASE_URI = 'sqlite:///instance/llanero.db'
    LOG_LEVEL = 'INFO'
    
    @staticmethod
    def init_app(app):
        ProductionConfig.init_app(app)
        
        # Log to stdout for Docker
        import logging
        import sys
        
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(logging.Formatter(
            ProductionConfig.LOG_FORMAT
        ))
        stream_handler.setLevel(getattr(logging, app.config['LOG_LEVEL']))
        app.logger.addHandler(stream_handler)


class RailwayConfig(ProductionConfig):
    """Configuration for Railway deployment."""
    
    # Railway provides PORT environment variable
    PORT = int(os.environ.get('PORT', 8000))
    
    # Railway-specific database configuration
    if os.environ.get('DATABASE_URL'):
        SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    else:
        # Use Railway's volume for SQLite persistence
        SQLALCHEMY_DATABASE_URI = 'sqlite:////app/data/llanero.db'
    
    @staticmethod
    def init_app(app):
        ProductionConfig.init_app(app)
        
        # Railway logging - log to stdout
        import logging
        import sys
        
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s'
        ))
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)


class RenderConfig(ProductionConfig):
    """Configuration for Render deployment."""
    
    # Render provides PORT environment variable
    PORT = int(os.environ.get('PORT', 10000))
    
    # Render-specific settings
    if os.environ.get('DATABASE_URL'):
        SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    
    @staticmethod
    def init_app(app):
        ProductionConfig.init_app(app)
        
        # Render logging - structured logging
        import logging
        import sys
        import json
        
        class JsonFormatter(logging.Formatter):
            def format(self, record):
                log_entry = {
                    'timestamp': self.formatTime(record, self.datefmt),
                    'level': record.levelname,
                    'message': record.getMessage(),
                    'module': record.module,
                    'function': record.funcName,
                    'line': record.lineno
                }
                return json.dumps(log_entry)
        
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)


# Configuration mapping
config = {
    'production': ProductionConfig,
    'docker': DockerConfig,
    'railway': RailwayConfig,
    'render': RenderConfig,
    'default': ProductionConfig
}
