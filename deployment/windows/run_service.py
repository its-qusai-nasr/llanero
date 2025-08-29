#!/usr/bin/env python3
"""
Windows Service Runner for Llanero Library Management App
Uses Waitress WSGI server for production on Windows
"""
import os
import sys
import logging
from pathlib import Path
import time
import signal

# Add the project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Configure logging before importing the app
log_dir = project_root / 'logs'
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'llanero_service.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Set production environment
os.environ['FLASK_ENV'] = 'production'

# Import after environment is set
from waitress import serve
from app import create_app

# Global app instance
app = None
server = None

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    logger.info(f"Received signal {signum}, shutting down...")
    if server:
        server.close()
    sys.exit(0)

def create_pid_file():
    """Create a PID file for the service"""
    pid_file = project_root / 'llanero.pid'
    with open(pid_file, 'w') as f:
        f.write(str(os.getpid()))
    return pid_file

def remove_pid_file():
    """Remove the PID file"""
    pid_file = project_root / 'llanero.pid'
    if pid_file.exists():
        pid_file.unlink()

def main():
    """Main service entry point"""
    global app, server
    
    try:
        logger.info("Starting Llanero Library Management Service...")
        
        # Create PID file
        pid_file = create_pid_file()
        logger.info(f"PID file created: {pid_file}")
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
        
        # Create Flask app
        app = create_app('production')
        logger.info("Flask application created successfully")
        
        # Store start time for uptime calculation
        start_time_file = Path('/tmp/llanero_start_time')
        if sys.platform == 'win32':
            start_time_file = project_root / 'logs' / 'start_time.txt'
        
        with open(start_time_file, 'w') as f:
            f.write(str(time.time()))
        
        # Configure Waitress
        host = '0.0.0.0'
        port = int(os.environ.get('PORT', 8000))
        threads = int(os.environ.get('WAITRESS_THREADS', 4))
        
        logger.info(f"Starting Waitress server on {host}:{port} with {threads} threads")
        
        # Start the server
        serve(
            app,
            host=host,
            port=port,
            threads=threads,
            url_scheme='http',
            ident='Llanero Library Management',
            cleanup_interval=30,
            channel_timeout=120,
            connection_limit=100,
            # Enable access logging
            _quiet=False
        )
        
    except Exception as e:
        logger.error(f"Service failed to start: {str(e)}", exc_info=True)
        remove_pid_file()
        sys.exit(1)
    finally:
        remove_pid_file()
        logger.info("Service stopped")

if __name__ == '__main__':
    main()
