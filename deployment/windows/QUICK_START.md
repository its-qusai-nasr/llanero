# Llanero Library Management - Windows 11 Quick Start Guide

## 🚀 Quick Deployment (Choose One Method)

### Method A: Docker Desktop (Easiest)

1. **Install Docker Desktop**
   - Download from: https://www.docker.com/products/docker-desktop/
   - Restart computer after installation

2. **Run Deployment Script**
   ```cmd
   cd C:\llanero\deployment\windows
   docker_deploy.bat
   ```

3. **Access Application**
   - Open: http://localhost

### Method B: Native Windows Service

1. **Run Installation Script as Administrator**
   ```cmd
   cd C:\llanero\deployment\windows
   install.bat
   ```

2. **Follow the prompts**
   - The script will install everything automatically

3. **Access Application**
   - Open: http://localhost:8000

---

## 📋 Post-Installation Checklist

- [ ] Change the SECRET_KEY in `.env` file
- [ ] Set up automated backups (run `setup_backup.bat`)
- [ ] Configure monitoring alerts (run `setup_monitoring.bat`)
- [ ] Test the application with sample data
- [ ] Configure firewall rules if needed

---

## 🛠️ Daily Management

### Start/Stop Application

**Docker:**
```cmd
docker-compose -f docker-compose.production.yml up -d    # Start
docker-compose -f docker-compose.production.yml down      # Stop
```

**Windows Service:**
```cmd
net start LlaneroLibrary    # Start
net stop LlaneroLibrary     # Stop
```

### View Logs

**Docker:**
```cmd
docker-compose -f docker-compose.production.yml logs -f
```

**Windows Service:**
```cmd
type C:\llanero\logs\llanero.log
```

### Manual Backup
```cmd
C:\llanero\backup_now.bat
```

### Health Check
```cmd
curl http://localhost:8000/health
```

---

## 🆘 Troubleshooting

### Application Won't Start
1. Check if port 80/8000 is already in use
2. Verify Python/Docker installation
3. Check logs for errors

### Database Issues
1. Stop the service
2. Delete `llanero.db-journal` if it exists
3. Restart the service

### Can't Access from Network
1. Check Windows Firewall settings
2. Ensure the service is running
3. Try using computer name instead of localhost

---

## 📞 Support Resources

- **Logs Location**: `C:\llanero\logs\`
- **Backups Location**: `C:\llanero\backups\`
- **Configuration**: `C:\llanero\.env`
- **Health Dashboard**: http://localhost:8000/health

For detailed documentation, see `WINDOWS_DEPLOYMENT_GUIDE.md`
