# Llanero Library Management - Windows Deployment Package

## 📦 Package Contents

This deployment package provides a comprehensive solution for deploying the Llanero Library Management App on Windows 11 production servers.

### Core Components

1. **Docker Deployment** (`docker_deploy.bat`, `docker-compose.production.yml`)
   - Containerized deployment using Docker Desktop
   - Includes Redis caching, Nginx proxy, and automated backups
   - Best for: Easy updates, isolation, and scalability

2. **Native Windows Service** (`install.bat`, `run_service.py`, `install_service.bat`)
   - Direct installation as a Windows service using NSSM
   - Uses Waitress WSGI server for production
   - Best for: Systems without Docker or requiring native integration

3. **Automated Backups** (`backup_manager.py`, `setup_backup.bat`)
   - Scheduled daily backups via Windows Task Scheduler
   - Configurable retention and compression
   - Supports future cloud backup integration

4. **Health Monitoring** (`monitor.py`, `setup_monitoring.bat`)
   - Continuous health checks with alerts
   - Windows notifications and optional email alerts
   - Tracks response times, system resources, and database health

5. **Production Configuration** (`env.production.template`, `config_production.py`)
   - Optimized settings for Windows production environment
   - Security headers, rate limiting, and caching
   - Windows-specific path configurations

## 🚀 Deployment Methods

### Method 1: Docker (Recommended)
- **Pros**: Easy updates, better isolation, includes all services
- **Cons**: Requires Docker Desktop license for commercial use
- **Use**: `docker_deploy.bat`

### Method 2: Native Windows Service
- **Pros**: No Docker required, native Windows integration
- **Cons**: Manual dependency management, less isolation
- **Use**: `install.bat`

## 🔒 Security Features

- **Environment-based configuration** (never commit .env files)
- **HTTPS support** via Nginx (SSL certificates required)
- **Security headers** automatically applied
- **Rate limiting** to prevent abuse
- **Automated backups** with encryption support (future)

## 📊 Monitoring & Maintenance

- **Health endpoint**: `/health` - Comprehensive system status
- **Metrics endpoint**: `/metrics` - Performance statistics
- **Automated alerts**: Windows notifications and email
- **Log rotation**: Automatic log management
- **Database optimization**: Weekly vacuum scheduled

## 🛠️ Management Tools

### Desktop Shortcuts Created
- **Llanero - Health Check**: Run manual health check
- **Llanero - Backup Now**: Create immediate backup
- **Llanero - View Backups**: Browse backup files
- **Llanero - Dashboard**: Open health dashboard

### Command-Line Tools
```cmd
# Service management
net start/stop LlaneroLibrary

# Backup management
python backup_manager.py [backup|restore|list|cleanup]

# Health monitoring
python monitor.py [--once|--json]

# Docker management
docker-compose -f docker-compose.production.yml [up|down|logs|ps]
```

## 📋 System Requirements

- **Windows 11** (64-bit)
- **Python 3.11+** (for native deployment)
- **Docker Desktop** (for containerized deployment)
- **4GB RAM** minimum (8GB recommended)
- **10GB disk space** (plus data growth)
- **Administrator access** for installation

## 🔧 Configuration

### Environment Variables (.env)
- `SECRET_KEY`: Change to random value for production
- `DATABASE_URL`: SQLite by default, can use PostgreSQL
- `FLASK_ENV`: Set to 'production'
- `BACKUP_PATH`: Backup storage location
- `MAIL_*`: Email configuration for alerts

### Ports Used
- **80**: Main application (Docker)
- **8000**: Main application (Native)
- **443**: HTTPS (if configured)
- **6379**: Redis cache (optional)

## 📈 Performance Optimization

- **Gunicorn/Waitress**: Production WSGI servers
- **Redis caching**: Improved response times
- **Database connection pooling**: Better concurrency
- **Static file serving**: Via Nginx in Docker setup
- **Health checks**: Automatic restart on failure

## 🆘 Troubleshooting

See `WINDOWS_DEPLOYMENT_GUIDE.md` for detailed troubleshooting steps.

Common issues:
- Port conflicts: Change ports in configuration
- Database locked: Stop service, delete journal file
- Service won't start: Check logs in `C:\llanero\logs\`

## 📝 License & Support

This deployment package is part of the Llanero Library Management System.
For support, check the application logs or health endpoint first.
