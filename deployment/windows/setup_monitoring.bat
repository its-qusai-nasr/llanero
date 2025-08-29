@echo off
REM Setup Health Monitoring for Llanero Library Management
REM Configures continuous monitoring with alerts

echo ========================================
echo Llanero Health Monitoring Setup
echo ========================================
echo.

REM Check if running as admin
net session >nul 2>&1
if %errorLevel% NEQ 0 (
    echo ERROR: This script must be run as Administrator!
    pause
    exit /b 1
)

REM Set variables
set TASK_NAME=LlaneroMonitor
set APP_DIR=C:\llanero
set PYTHON_PATH=%APP_DIR%\venv\Scripts\python.exe
set MONITOR_SCRIPT=%APP_DIR%\deployment\windows\monitor.py

REM Check if python exists
if not exist "%PYTHON_PATH%" (
    echo ERROR: Python virtual environment not found at %PYTHON_PATH%
    pause
    exit /b 1
)

echo Installing monitoring dependencies...
"%PYTHON_PATH%" -m pip install requests psutil win10toast

REM Delete existing task if it exists
schtasks /query /tn "%TASK_NAME%" >nul 2>&1
if %errorLevel% EQU 0 (
    echo Removing existing monitoring task...
    schtasks /delete /tn "%TASK_NAME%" /f
)

echo Creating monitoring configuration...

REM Create monitoring configuration
set CONFIG_FILE=%APP_DIR%\deployment\windows\monitor_config.json
(
echo {
echo   "app_url": "http://localhost:8000",
echo   "check_interval": 300,
echo   "timeout": 10,
echo   "retry_count": 3,
echo   "alerts": {
echo     "enabled": true,
echo     "email": {
echo       "enabled": false,
echo       "smtp_server": "smtp.gmail.com",
echo       "smtp_port": 587,
echo       "username": "your-email@gmail.com",
echo       "password": "your-app-password",
echo       "from_email": "your-email@gmail.com",
echo       "to_emails": ["admin@example.com"]
echo     },
echo     "log_file": true,
echo     "windows_notification": true
echo   },
echo   "thresholds": {
echo     "response_time_ms": 1000,
echo     "memory_usage_percent": 85,
echo     "disk_usage_percent": 90,
echo     "error_rate_percent": 5
echo   },
echo   "endpoints": {
echo     "health": "/health",
echo     "home": "/",
echo     "customers": "/customers",
echo     "sessions": "/sessions",
echo     "reports": "/reports"
echo   },
echo   "database_path": "C:\\llanero\\instance\\llanero.db",
echo   "metrics_file": "C:\\llanero\\logs\\metrics.jsonl"
echo }
) > "%CONFIG_FILE%"

echo.
echo Choose monitoring mode:
echo 1. Run as Windows Service (continuous monitoring)
echo 2. Run as Scheduled Task (periodic checks)
echo 3. Manual monitoring only
echo.
choice /C 123 /M "Select option"

if errorlevel 3 goto :manual_only
if errorlevel 2 goto :scheduled_task
if errorlevel 1 goto :service_mode

:service_mode
echo.
echo Setting up continuous monitoring service...

REM Create monitoring service wrapper
set SERVICE_WRAPPER=%APP_DIR%\deployment\windows\monitor_service.py
(
echo import subprocess
echo import sys
echo import os
echo.
echo # Add monitoring script directory to path
echo script_dir = os.path.dirname(os.path.abspath(__file__^)^)
echo.
echo # Run the monitor
echo subprocess.run([sys.executable, os.path.join(script_dir, 'monitor.py'^), '--config', os.path.join(script_dir, 'monitor_config.json'^)]^)
) > "%SERVICE_WRAPPER%"

REM Install as service using NSSM
set NSSM_PATH=C:\nssm\nssm-2.24\win64\nssm.exe
if exist "%NSSM_PATH%" (
    "%NSSM_PATH%" install LlaneroMonitor "%PYTHON_PATH%" "%SERVICE_WRAPPER%"
    "%NSSM_PATH%" set LlaneroMonitor AppDirectory "%APP_DIR%"
    "%NSSM_PATH%" set LlaneroMonitor DisplayName "Llanero Health Monitor"
    "%NSSM_PATH%" set LlaneroMonitor Description "Monitors Llanero Library Management System health"
    "%NSSM_PATH%" set LlaneroMonitor Start SERVICE_AUTO_START
    "%NSSM_PATH%" set LlaneroMonitor DependOnService LlaneroLibrary
    
    echo Starting monitoring service...
    net start LlaneroMonitor
) else (
    echo WARNING: NSSM not found. Cannot install as service.
    goto :scheduled_task
)
goto :create_shortcuts

:scheduled_task
echo.
echo Setting up scheduled monitoring task...

REM Create scheduled task for every 5 minutes
schtasks /create /tn "%TASK_NAME%" /tr "\"%PYTHON_PATH%\" \"%MONITOR_SCRIPT%\" --once --config \"%CONFIG_FILE%\"" /sc minute /mo 5 /ru SYSTEM /rl highest /f

if %errorLevel% EQU 0 (
    echo Monitoring task created successfully!
    echo Health checks will run every 5 minutes.
) else (
    echo ERROR: Failed to create scheduled task
)
goto :create_shortcuts

:manual_only
echo.
echo Manual monitoring configured.
echo Use the desktop shortcuts to run health checks.

:create_shortcuts
echo.
echo Creating monitoring shortcuts...

set DESKTOP=%USERPROFILE%\Desktop

REM Health Check Now shortcut
set CHECK_NOW=%APP_DIR%\check_health.bat
(
echo @echo off
echo echo Running health check...
echo "%PYTHON_PATH%" "%MONITOR_SCRIPT%" --once --config "%CONFIG_FILE%"
echo echo.
echo pause
) > "%CHECK_NOW%"

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESKTOP%\Llanero - Health Check.lnk'); $s.TargetPath = '%CHECK_NOW%'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,23'; $s.Save()"

REM View Metrics shortcut
set VIEW_METRICS=%APP_DIR%\view_metrics.bat
(
echo @echo off
echo if exist "C:\llanero\logs\metrics.jsonl" (
echo   echo Recent health metrics:
echo   echo.
echo   powershell -Command "Get-Content 'C:\llanero\logs\metrics.jsonl' -Tail 10 | ConvertFrom-Json | Format-List"
echo ) else (
echo   echo No metrics found yet.
echo )
echo pause
) > "%VIEW_METRICS%"

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESKTOP%\Llanero - View Metrics.lnk'); $s.TargetPath = '%VIEW_METRICS%'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,24'; $s.Save()"

REM Monitor Dashboard (opens in browser)
set DASHBOARD=%APP_DIR%\open_dashboard.bat
(
echo @echo off
echo start http://localhost:8000/health
echo start http://localhost:8000/metrics
) > "%DASHBOARD%"

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESKTOP%\Llanero - Dashboard.lnk'); $s.TargetPath = '%DASHBOARD%'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,220'; $s.Save()"

echo.
echo ========================================
echo Monitoring Setup Complete!
echo ========================================
echo.
echo Monitoring configuration saved to: %CONFIG_FILE%
echo.
echo Desktop shortcuts created:
echo   - "Llanero - Health Check" : Run manual health check
echo   - "Llanero - View Metrics" : View recent metrics
echo   - "Llanero - Dashboard"    : Open health dashboard
echo.
echo To configure email alerts:
echo   1. Edit %CONFIG_FILE%
echo   2. Set email.enabled to true
echo   3. Add your SMTP credentials
echo   4. Restart the monitoring service/task
echo.

REM Test monitoring
choice /C YN /M "Do you want to run a test health check now"
if errorlevel 2 goto :end

echo.
echo Running test health check...
"%PYTHON_PATH%" "%MONITOR_SCRIPT%" --once --config "%CONFIG_FILE%"

:end
pause
