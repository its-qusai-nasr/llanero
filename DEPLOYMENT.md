# Llanero Library Management System - Deployment Guide

## 🚀 Quick Deployment Options

The Llanero Library Management System can be deployed on multiple platforms. Choose the option that best fits your needs:

### 1. Railway (Recommended - Free Tier Available)

Railway offers the simplest deployment process with automatic builds from Git.

#### Steps:
1. **Sign up** at [railway.app](https://railway.app)
2. **Connect your repository** to Railway
3. **Deploy automatically** - Railway will detect the `railway.toml` configuration
4. **Set environment variables**:
   ```
   FLASK_SECRET_KEY=your-secure-random-key
   LIBRARY_NAME=Your Library Name
   ```
5. **Deploy!** - Your app will be live in minutes

#### Configuration:
- The `railway.toml` file is already configured
- Automatic database initialization on first deploy
- Health checks enabled
- Auto-scaling configured

### 2. Render (Free Tier Available)

Render provides excellent performance with built-in SSL and global CDN.

#### Steps:
1. **Sign up** at [render.com](https://render.com)
2. **Create a new Web Service** from your Git repository
3. **Use the render.yaml** configuration (already included)
4. **Set environment variables**:
   ```
   FLASK_SECRET_KEY=your-secure-random-key
   LIBRARY_NAME=Your Library Name
   ```
5. **Deploy!**

#### Features:
- Automatic SSL certificates
- Global CDN
- Auto-scaling
- Health checks
- Database backups

### 3. Docker Deployment

Perfect for self-hosting or cloud providers that support Docker.

#### Quick Start:
```bash
# Clone the repository
git clone <your-repo-url>
cd llanero

# Build and run with Docker Compose
docker-compose up -d

# Access at http://localhost:8000
```

#### Production Deployment:
```bash
# Build the production image
docker build -t llanero-library .

# Run with environment variables
docker run -d \
  --name llanero \
  -p 8000:8000 \
  -e FLASK_SECRET_KEY=your-secure-key \
  -e LIBRARY_NAME="Your Library" \
  -v $(pwd)/instance:/app/instance \
  -v $(pwd)/logs:/app/logs \
  llanero-library
```

### 4. Manual Deployment (VPS/Cloud Server)

For full control over your deployment environment.

#### Requirements:
- Python 3.9+
- SQLite 3
- Nginx (recommended)
- Systemd (for service management)

#### Steps:

1. **Setup Server**:
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip python3-venv nginx sqlite3
   ```

2. **Deploy Application**:
   ```bash
   # Clone repository
   git clone <your-repo-url> /opt/llanero
   cd /opt/llanero
   
   # Create virtual environment
   python3 -m venv venv
   source venv/bin/activate
   
   # Install dependencies
   pip install -r requirements.txt
   
   # Initialize database
   python run.py init-db
   ```

3. **Create Systemd Service**:
   ```bash
   sudo tee /etc/systemd/system/llanero.service > /dev/null <<EOF
   [Unit]
   Description=Llanero Library Management System
   After=network.target
   
   [Service]
   Type=exec
   User=www-data
   WorkingDirectory=/opt/llanero
   Environment=PATH=/opt/llanero/venv/bin
   Environment=FLASK_ENV=production
   Environment=FLASK_SECRET_KEY=your-secure-key
   ExecStart=/opt/llanero/venv/bin/gunicorn --bind 127.0.0.1:8000 --workers 4 run:app
   Restart=always
   
   [Install]
   WantedBy=multi-user.target
   EOF
   
   # Enable and start service
   sudo systemctl enable llanero
   sudo systemctl start llanero
   ```

4. **Configure Nginx**:
   ```bash
   sudo tee /etc/nginx/sites-available/llanero > /dev/null <<EOF
   server {
       listen 80;
       server_name your-domain.com;
       
       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host \$host;
           proxy_set_header X-Real-IP \$remote_addr;
           proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto \$scheme;
       }
   }
   EOF
   
   # Enable site
   sudo ln -s /etc/nginx/sites-available/llanero /etc/nginx/sites-enabled/
   sudo nginx -t
   sudo systemctl reload nginx
   ```

## 🔧 Environment Variables

Configure these environment variables for your deployment:

### Required Variables:
```bash
FLASK_SECRET_KEY=your-very-secure-random-key-here
FLASK_ENV=production
```

### Optional Variables:
```bash
# Application Settings
LIBRARY_NAME="Your Library Name"
CURRENCY_SYMBOL="$"
TIMEZONE="America/New_York"

# Database (for PostgreSQL deployments)
DATABASE_URL=postgresql://user:password@host:port/database

# Email Notifications (optional)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_DEFAULT_SENDER=your-email@gmail.com

# Cache/Redis (optional)
REDIS_URL=redis://localhost:6379/0

# Feature Flags
ENABLE_ANALYTICS=true
ENABLE_EXPORT=true
ENABLE_NOTIFICATIONS=false

# Logging
LOG_LEVEL=INFO
```

## 🔒 Security Considerations

### 1. Secret Key
Always use a strong, random secret key:
```python
import secrets
print(secrets.token_hex(32))
```

### 2. Database Security
- Use PostgreSQL for production (better than SQLite)
- Enable SSL connections
- Regular backups
- Restrict database access

### 3. HTTPS/SSL
- Always use HTTPS in production
- Use services like Let's Encrypt for free SSL certificates
- Configure proper security headers

### 4. Environment Security
- Never commit secrets to version control
- Use environment variables or secret management services
- Regularly rotate credentials

## 📊 Monitoring & Maintenance

### Health Checks
The application includes comprehensive health check endpoints:

- **`/health`** - Complete health status
- **`/health/ready`** - Readiness check
- **`/health/live`** - Liveness check
- **`/metrics`** - Basic metrics

### Monitoring
Set up monitoring for:
- Application uptime
- Response times
- Database performance
- Error rates
- Resource usage

### Backup Strategy
1. **Database Backups**:
   ```bash
   # SQLite backup
   sqlite3 instance/llanero.db ".backup backup_$(date +%Y%m%d_%H%M%S).db"
   
   # PostgreSQL backup
   pg_dump $DATABASE_URL > backup_$(date +%Y%m%d_%H%M%S).sql
   ```

2. **Automated Backups**:
   - Set up daily automated backups
   - Store backups in cloud storage (S3, Google Cloud, etc.)
   - Test backup restoration regularly

### Log Management
- Monitor application logs for errors
- Set up log rotation to prevent disk space issues
- Consider centralized logging (ELK stack, CloudWatch, etc.)

## 🔄 Updates & Maintenance

### Application Updates
```bash
# Pull latest code
git pull origin main

# Update dependencies
pip install -r requirements.txt

# Run database migrations (if any)
python run.py db upgrade

# Restart application
sudo systemctl restart llanero
```

### Database Maintenance
```bash
# Run database optimization
sqlite3 instance/llanero.db "VACUUM; REINDEX;"

# Check database integrity
sqlite3 instance/llanero.db "PRAGMA integrity_check;"
```

## 🆘 Troubleshooting

### Common Issues

1. **Database Connection Errors**:
   - Check database file permissions
   - Verify DATABASE_URL format
   - Ensure database server is running

2. **Permission Errors**:
   - Check file/directory permissions
   - Verify user/group ownership
   - Ensure log directory is writable

3. **Performance Issues**:
   - Monitor resource usage
   - Check database query performance
   - Consider adding indexes
   - Scale horizontally if needed

4. **Memory Issues**:
   - Monitor memory usage
   - Restart application periodically
   - Consider using application servers with memory limits

### Getting Help
- Check application logs: `tail -f logs/llanero.log`
- Monitor system resources: `htop`, `df -h`
- Check service status: `systemctl status llanero`
- Verify network connectivity
- Review configuration files

## 📈 Scaling Considerations

### Vertical Scaling
- Increase server resources (CPU, RAM)
- Optimize database queries
- Enable caching (Redis)

### Horizontal Scaling
- Use load balancers
- Deploy multiple application instances
- Use shared database
- Implement session storage (Redis)

### Database Scaling
- Consider PostgreSQL for better concurrent access
- Implement read replicas
- Use connection pooling
- Optimize database indexes

---

## 🎯 Quick Deployment Commands

### Railway:
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway link
railway up
```

### Docker:
```bash
docker-compose up -d
```

### Manual:
```bash
git clone <repo>
cd llanero
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py init-db
gunicorn --bind 0.0.0.0:8000 run:app
```

Your Llanero Library Management System is now ready for production! 🎉
