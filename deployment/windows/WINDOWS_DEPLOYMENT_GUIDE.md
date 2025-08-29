# Llanero Library Management App - Windows 11 Production Deployment Guide

## Overview
This guide provides two methods for deploying the Llanero Library Management App on Windows 11:
1. **Docker Desktop** (Recommended) - Easier to manage and update
2. **Native Windows Service** - Direct installation without Docker

## Prerequisites
- Windows 11 (64-bit)
- Administrator access
- At least 4GB RAM available
- 10GB free disk space

---

## Method 1: Docker Desktop Deployment (Recommended)

### Step 1: Install Docker Desktop
1. Download Docker Desktop from: https://www.docker.com/products/docker-desktop/
2. Run the installer as Administrator
3. Enable WSL 2 during installation
4. Restart your computer when prompted

### Step 2: Clone the Repository
```powershell
# Open PowerShell as Administrator
cd C:\
git clone https://github.com/yourusername/llanero.git
cd llanero
```

### Step 3: Configure Production Environment
```powershell
# Copy the production environment template
copy deployment\windows\.env.production .env

# Edit the .env file with your production values
notepad .env
```

### Step 4: Build and Run with Docker Compose
```powershell
# Build the Docker images
docker-compose -f docker-compose.production.yml build

# Start the application
docker-compose -f docker-compose.production.yml up -d

# Initialize the database
docker-compose -f docker-compose.production.yml exec web flask init-db
```

### Step 5: Configure Windows Firewall
```powershell
# Allow port 80 for HTTP
New-NetFirewallRule -DisplayName "Llanero HTTP" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow

# Allow port 443 for HTTPS (if using SSL)
New-NetFirewallRule -DisplayName "Llanero HTTPS" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow
```

### Step 6: Enable Auto-Start
Docker Desktop automatically restarts containers with the `restart: unless-stopped` policy.

---

## Method 2: Native Windows Service Deployment

### Step 1: Install Python 3.11
1. Download Python 3.11 from: https://www.python.org/downloads/
2. During installation, check "Add Python to PATH"
3. Install for all users

### Step 2: Install NSSM (Service Manager)
```powershell
# Download NSSM
Invoke-WebRequest -Uri "https://nssm.cc/release/nssm-2.24.zip" -OutFile "nssm.zip"
Expand-Archive -Path "nssm.zip" -DestinationPath "C:\nssm"
```

### Step 3: Setup Application
```powershell
# Create application directory
mkdir C:\llanero
cd C:\llanero

# Clone repository
git clone https://github.com/yourusername/llanero.git .

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate

# Install dependencies
pip install -r requirements.txt
pip install waitress  # Production WSGI server for Windows
```

### Step 4: Configure Production Environment
```powershell
# Copy production configuration
copy deployment\windows\.env.production .env
copy deployment\windows\production_config.py config_production.py
```

### Step 5: Initialize Database
```powershell
# Set environment variables
$env:FLASK_APP = "run.py"
$env:FLASK_ENV = "production"

# Initialize database
flask init-db
```

### Step 6: Install as Windows Service
```powershell
# Run as Administrator
C:\nssm\nssm-2.24\win64\nssm.exe install LlaneroLibrary C:\llanero\venv\Scripts\python.exe C:\llanero\deployment\windows\run_service.py

# Configure service
C:\nssm\nssm-2.24\win64\nssm.exe set LlaneroLibrary AppDirectory C:\llanero
C:\nssm\nssm-2.24\win64\nssm.exe set LlaneroLibrary DisplayName "Llanero Library Management"
C:\nssm\nssm-2.24\win64\nssm.exe set LlaneroLibrary Description "Library Management System"
C:\nssm\nssm-2.24\win64\nssm.exe set LlaneroLibrary Start SERVICE_AUTO_START

# Start the service
net start LlaneroLibrary
```

---

## Post-Installation Configuration

### 1. Setup Automated Backups
```powershell
# Run the backup setup script
.\deployment\windows\setup_backup.bat
```

### 2. Configure Monitoring
```powershell
# Setup health monitoring
.\deployment\windows\setup_monitoring.bat
```

### 3. SSL Certificate (Optional)
For HTTPS support:
1. Obtain an SSL certificate
2. Place certificate files in `ssl/` directory
3. Update nginx configuration in docker-compose

---

## Accessing the Application

- **Local Access**: http://localhost
- **Network Access**: http://[YOUR-COMPUTER-IP]
- **Health Check**: http://localhost/health

## Management Commands

### Docker Method:
```powershell
# View logs
docker-compose -f docker-compose.production.yml logs -f

# Restart application
docker-compose -f docker-compose.production.yml restart

# Stop application
docker-compose -f docker-compose.production.yml down

# Backup database
docker-compose -f docker-compose.production.yml exec web python backup_db.py
```

### Native Service Method:
```powershell
# View service status
sc query LlaneroLibrary

# View logs
Get-Content C:\llanero\logs\llanero.log -Tail 50 -Wait

# Restart service
Restart-Service LlaneroLibrary

# Stop service
Stop-Service LlaneroLibrary

# Start service
Start-Service LlaneroLibrary
```

## Troubleshooting

### Common Issues:

1. **Port Already in Use**
   ```powershell
   # Find process using port 80
   netstat -ano | findstr :80
   # Kill the process
   taskkill /PID [PROCESS_ID] /F
   ```

2. **Database Locked**
   - Stop the service
   - Delete `instance/llanero.db-journal` if exists
   - Restart the service

3. **Service Won't Start**
   - Check logs in `C:\llanero\logs\`
   - Verify Python path is correct
   - Ensure all dependencies are installed

4. **Docker Issues**
   - Restart Docker Desktop
   - Reset Docker to factory defaults if needed
   - Ensure WSL 2 is properly installed

## Security Considerations

1. **Change Default Passwords**
   - Update SECRET_KEY in .env
   - Use strong passwords

2. **Firewall Configuration**
   - Only open necessary ports
   - Restrict access to local network if needed

3. **Regular Updates**
   ```powershell
   # Update application
   git pull origin main
   docker-compose -f docker-compose.production.yml build
   docker-compose -f docker-compose.production.yml up -d
   ```

4. **Backup Strategy**
   - Daily automated backups
   - Store backups on separate drive
   - Test restore procedure regularly

## Performance Optimization

1. **Resource Allocation**
   - Docker: Adjust in Docker Desktop settings
   - Native: Set service priority in Task Manager

2. **Database Maintenance**
   ```powershell
   # Run weekly
   docker-compose -f docker-compose.production.yml exec web python manage.py vacuum_db
   ```

3. **Log Rotation**
   - Configured automatically in both methods
   - Keeps last 30 days of logs

## Support

For issues or questions:
1. Check application logs
2. Verify health endpoint: http://localhost/health
3. Review error messages in browser console
4. Contact support with log files
