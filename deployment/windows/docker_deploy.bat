@echo off
REM Docker deployment script for Windows
REM Simplified deployment using Docker Desktop

echo ================================================================================
echo                 Llanero Library - Docker Deployment for Windows
echo ================================================================================
echo.

REM Check if Docker is running
docker version >nul 2>&1
if %errorLevel% NEQ 0 (
    echo ERROR: Docker is not running or not installed!
    echo Please install Docker Desktop from https://www.docker.com/products/docker-desktop/
    echo.
    echo After installation:
    echo   1. Start Docker Desktop
    echo   2. Wait for it to fully start
    echo   3. Run this script again
    pause
    exit /b 1
)

echo Docker is running. Proceeding with deployment...
echo.

REM Set working directory
cd /d %~dp0\..\..

REM Check if .env exists
if not exist ".env" (
    echo Creating .env file from template...
    copy deployment\windows\env.production.template .env
    echo.
    echo IMPORTANT: Please edit the .env file with your configuration
    notepad .env
    pause
)

REM Stop existing containers
echo.
echo Stopping existing containers (if any)...
docker-compose -f docker-compose.production.yml down

REM Build images
echo.
echo Building Docker images...
docker-compose -f docker-compose.production.yml build

if %errorLevel% NEQ 0 (
    echo ERROR: Docker build failed!
    pause
    exit /b 1
)

REM Start services
echo.
echo Starting services...
docker-compose -f docker-compose.production.yml up -d

if %errorLevel% NEQ 0 (
    echo ERROR: Failed to start services!
    pause
    exit /b 1
)

REM Wait for services to start
echo.
echo Waiting for services to start...
timeout /t 10 /nobreak >nul

REM Initialize database
echo.
echo Initializing database...
docker-compose -f docker-compose.production.yml exec -T web flask init-db

REM Check health
echo.
echo Checking application health...
curl -f http://localhost/health >nul 2>&1
if %errorLevel% EQU 0 (
    echo Health check passed!
) else (
    echo WARNING: Health check failed. The application may still be starting up.
)

REM Show status
echo.
echo ================================================================================
echo Deployment Status:
echo ================================================================================
docker-compose -f docker-compose.production.yml ps

echo.
echo ================================================================================
echo Deployment Complete!
echo ================================================================================
echo.
echo Access the application at:
echo   - http://localhost
echo   - http://%COMPUTERNAME%
echo   - http://%COMPUTERNAME%.local
echo.
echo Useful commands:
echo   - View logs:        docker-compose -f docker-compose.production.yml logs -f
echo   - Stop services:    docker-compose -f docker-compose.production.yml down
echo   - Restart services: docker-compose -f docker-compose.production.yml restart
echo   - Backup database:  docker-compose -f docker-compose.production.yml exec web python deployment/windows/backup_manager.py backup
echo.

REM Open in browser
choice /C YN /M "Do you want to open the application in your browser"
if errorlevel 1 (
    start http://localhost
)

pause
