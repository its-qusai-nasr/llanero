#!/usr/bin/env python3
"""
Health Monitoring Script for Llanero Library Management App
Monitors application health, performance, and sends alerts
"""
import os
import sys
import time
import json
import requests
import logging
import smtplib
import socket
from datetime import datetime, timedelta
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
log_dir = project_root / 'logs'
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'monitor.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class HealthMonitor:
    def __init__(self, config_path=None):
        """Initialize health monitor with configuration"""
        self.config = self.load_config(config_path)
        self.base_url = self.config['app_url']
        self.alert_history = {}
        self.metrics_history = []
        
    def load_config(self, config_path=None):
        """Load monitoring configuration"""
        default_config = {
            'app_url': 'http://localhost:8000',
            'check_interval': 60,  # seconds
            'timeout': 10,  # seconds
            'retry_count': 3,
            'alerts': {
                'enabled': True,
                'email': {
                    'enabled': False,
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'username': '',
                    'password': '',
                    'from_email': '',
                    'to_emails': []
                },
                'log_file': True,
                'windows_notification': True
            },
            'thresholds': {
                'response_time_ms': 1000,
                'memory_usage_percent': 90,
                'disk_usage_percent': 90,
                'error_rate_percent': 5
            },
            'endpoints': {
                'health': '/health',
                'metrics': '/metrics',
                'home': '/',
                'customers': '/customers',
                'sessions': '/sessions'
            }
        }
        
        if config_path and Path(config_path).exists():
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        
        return default_config
    
    def check_endpoint(self, endpoint_name, endpoint_path):
        """Check if an endpoint is responsive"""
        url = f"{self.base_url}{endpoint_path}"
        
        for attempt in range(self.config['retry_count']):
            try:
                start_time = time.time()
                response = requests.get(url, timeout=self.config['timeout'])
                response_time = (time.time() - start_time) * 1000  # ms
                
                result = {
                    'endpoint': endpoint_name,
                    'url': url,
                    'status_code': response.status_code,
                    'response_time_ms': round(response_time, 2),
                    'timestamp': datetime.now().isoformat(),
                    'success': response.status_code < 400,
                    'attempt': attempt + 1
                }
                
                # Parse health check response if available
                if endpoint_name == 'health' and response.status_code == 200:
                    try:
                        health_data = response.json()
                        result['health_data'] = health_data
                    except:
                        pass
                
                return result
                
            except requests.exceptions.Timeout:
                if attempt == self.config['retry_count'] - 1:
                    return {
                        'endpoint': endpoint_name,
                        'url': url,
                        'status_code': 0,
                        'response_time_ms': self.config['timeout'] * 1000,
                        'timestamp': datetime.now().isoformat(),
                        'success': False,
                        'error': 'Timeout',
                        'attempt': attempt + 1
                    }
                time.sleep(2)  # Wait before retry
                
            except Exception as e:
                if attempt == self.config['retry_count'] - 1:
                    return {
                        'endpoint': endpoint_name,
                        'url': url,
                        'status_code': 0,
                        'response_time_ms': 0,
                        'timestamp': datetime.now().isoformat(),
                        'success': False,
                        'error': str(e),
                        'attempt': attempt + 1
                    }
                time.sleep(2)
    
    def check_system_resources(self):
        """Check system resource usage"""
        try:
            import psutil
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('C:\\')
            
            # Process info if available
            process_info = None
            for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
                if 'python' in proc.info['name'].lower() and 'llanero' in ' '.join(proc.cmdline()).lower():
                    process_info = {
                        'pid': proc.info['pid'],
                        'memory_percent': round(proc.info['memory_percent'], 2),
                        'memory_mb': round(proc.memory_info().rss / 1024 / 1024, 2),
                        'threads': proc.num_threads()
                    }
                    break
            
            return {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory': {
                    'percent': memory.percent,
                    'available_mb': round(memory.available / 1024 / 1024, 2),
                    'total_mb': round(memory.total / 1024 / 1024, 2)
                },
                'disk': {
                    'percent': disk.percent,
                    'free_gb': round(disk.free / 1024 / 1024 / 1024, 2),
                    'total_gb': round(disk.total / 1024 / 1024 / 1024, 2)
                },
                'process': process_info
            }
            
        except ImportError:
            logger.warning("psutil not available, skipping system resource check")
            return None
        except Exception as e:
            logger.error(f"Failed to check system resources: {str(e)}")
            return None
    
    def check_database(self):
        """Check database status and size"""
        try:
            db_path = Path(self.config.get('database_path', 'C:/llanero/instance/llanero.db'))
            
            if not db_path.exists():
                return {
                    'status': 'error',
                    'error': 'Database file not found'
                }
            
            # Get file size
            size_mb = db_path.stat().st_size / 1024 / 1024
            
            # Check if database is locked
            try:
                import sqlite3
                conn = sqlite3.connect(str(db_path), timeout=5)
                
                # Run integrity check
                result = conn.execute("PRAGMA integrity_check").fetchone()
                integrity = result[0] if result else 'unknown'
                
                # Get table count
                tables = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
                
                conn.close()
                
                return {
                    'status': 'healthy',
                    'size_mb': round(size_mb, 2),
                    'integrity': integrity,
                    'tables': tables,
                    'timestamp': datetime.now().isoformat()
                }
                
            except sqlite3.OperationalError as e:
                return {
                    'status': 'error',
                    'error': 'Database locked or inaccessible',
                    'details': str(e),
                    'size_mb': round(size_mb, 2)
                }
                
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def send_alert(self, alert_type, message, details=None):
        """Send alert through configured channels"""
        alert_key = f"{alert_type}:{message}"
        
        # Rate limit alerts (don't send same alert more than once per hour)
        if alert_key in self.alert_history:
            last_sent = self.alert_history[alert_key]
            if datetime.now() - last_sent < timedelta(hours=1):
                return
        
        self.alert_history[alert_key] = datetime.now()
        
        # Log alert
        logger.warning(f"ALERT [{alert_type}]: {message}")
        if details:
            logger.warning(f"Details: {json.dumps(details, indent=2)}")
        
        # Windows notification
        if self.config['alerts']['windows_notification']:
            self.send_windows_notification(alert_type, message)
        
        # Email alert
        if self.config['alerts']['email']['enabled']:
            self.send_email_alert(alert_type, message, details)
    
    def send_windows_notification(self, title, message):
        """Send Windows notification"""
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(
                f"Llanero Alert: {title}",
                message,
                duration=10,
                threaded=True
            )
        except:
            # Fallback to Windows MSG command
            os.system(f'msg * /TIME:60 "Llanero Alert - {title}: {message}"')
    
    def send_email_alert(self, alert_type, message, details):
        """Send email alert"""
        try:
            email_config = self.config['alerts']['email']
            
            msg = MIMEMultipart()
            msg['From'] = email_config['from_email']
            msg['To'] = ', '.join(email_config['to_emails'])
            msg['Subject'] = f'Llanero Alert: {alert_type}'
            
            body = f"""
            Alert Type: {alert_type}
            Message: {message}
            Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            Server: {socket.gethostname()}
            
            Details:
            {json.dumps(details, indent=2) if details else 'No additional details'}
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port']) as server:
                server.starttls()
                server.login(email_config['username'], email_config['password'])
                server.send_message(msg)
                
            logger.info(f"Email alert sent: {alert_type}")
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {str(e)}")
    
    def analyze_metrics(self, current_check):
        """Analyze metrics and trigger alerts if needed"""
        thresholds = self.config['thresholds']
        
        # Check response time
        for endpoint, result in current_check['endpoints'].items():
            if result['success']:
                if result['response_time_ms'] > thresholds['response_time_ms']:
                    self.send_alert(
                        'SLOW_RESPONSE',
                        f"{endpoint} endpoint slow: {result['response_time_ms']}ms",
                        result
                    )
            else:
                self.send_alert(
                    'ENDPOINT_DOWN',
                    f"{endpoint} endpoint is down",
                    result
                )
        
        # Check system resources
        if current_check.get('system'):
            system = current_check['system']
            
            if system['memory']['percent'] > thresholds['memory_usage_percent']:
                self.send_alert(
                    'HIGH_MEMORY',
                    f"Memory usage critical: {system['memory']['percent']}%",
                    system['memory']
                )
            
            if system['disk']['percent'] > thresholds['disk_usage_percent']:
                self.send_alert(
                    'LOW_DISK_SPACE',
                    f"Disk space low: {system['disk']['free_gb']}GB free",
                    system['disk']
                )
        
        # Check database
        if current_check.get('database'):
            db = current_check['database']
            if db['status'] != 'healthy':
                self.send_alert(
                    'DATABASE_ERROR',
                    f"Database issue: {db.get('error', 'Unknown error')}",
                    db
                )
    
    def save_metrics(self, metrics):
        """Save metrics to file for historical analysis"""
        metrics_file = self.config.get('metrics_file', 'C:/llanero/logs/metrics.jsonl')
        
        try:
            with open(metrics_file, 'a') as f:
                f.write(json.dumps(metrics) + '\n')
        except Exception as e:
            logger.error(f"Failed to save metrics: {str(e)}")
    
    def run_check(self):
        """Run a complete health check"""
        logger.info("Running health check...")
        
        check_result = {
            'timestamp': datetime.now().isoformat(),
            'endpoints': {},
            'system': None,
            'database': None
        }
        
        # Check all endpoints
        for name, path in self.config['endpoints'].items():
            result = self.check_endpoint(name, path)
            check_result['endpoints'][name] = result
            
            # Log individual results
            if result['success']:
                logger.info(f"{name}: OK ({result['response_time_ms']}ms)")
            else:
                logger.error(f"{name}: FAILED - {result.get('error', 'Unknown error')}")
        
        # Check system resources
        check_result['system'] = self.check_system_resources()
        
        # Check database
        check_result['database'] = self.check_database()
        
        # Analyze and send alerts
        self.analyze_metrics(check_result)
        
        # Save metrics
        self.save_metrics(check_result)
        
        return check_result
    
    def run_continuous(self):
        """Run continuous monitoring"""
        logger.info(f"Starting continuous monitoring (interval: {self.config['check_interval']}s)")
        
        while True:
            try:
                self.run_check()
            except Exception as e:
                logger.error(f"Check failed: {str(e)}", exc_info=True)
            
            time.sleep(self.config['check_interval'])

def main():
    """Command-line interface for health monitor"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Llanero Health Monitor')
    parser.add_argument('--config', help='Configuration file path')
    parser.add_argument('--once', action='store_true', help='Run once and exit')
    parser.add_argument('--json', action='store_true', help='Output results as JSON')
    
    args = parser.parse_args()
    
    monitor = HealthMonitor(args.config)
    
    if args.once:
        result = monitor.run_check()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("\nHealth Check Results:")
            print("=" * 50)
            
            # Endpoints
            print("\nEndpoints:")
            for name, result in result['endpoints'].items():
                status = "✓" if result['success'] else "✗"
                print(f"  {status} {name}: {result.get('response_time_ms', 'N/A')}ms")
            
            # System
            if result.get('system'):
                print("\nSystem Resources:")
                print(f"  CPU: {result['system']['cpu_percent']}%")
                print(f"  Memory: {result['system']['memory']['percent']}% ({result['system']['memory']['available_mb']}MB free)")
                print(f"  Disk: {result['system']['disk']['percent']}% ({result['system']['disk']['free_gb']}GB free)")
            
            # Database
            if result.get('database'):
                print("\nDatabase:")
                db = result['database']
                if db['status'] == 'healthy':
                    print(f"  Status: {db['status']}")
                    print(f"  Size: {db['size_mb']}MB")
                    print(f"  Integrity: {db['integrity']}")
                else:
                    print(f"  Status: {db['status']}")
                    print(f"  Error: {db.get('error', 'Unknown')}")
    else:
        monitor.run_continuous()

if __name__ == '__main__':
    main()
