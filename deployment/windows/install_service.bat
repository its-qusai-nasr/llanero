@echo off
REM Llanero Library Management Service Installation Script
REM Run this script as Administrator

echo ========================================
echo Llanero Library Service Installation
echo ========================================
echo.

REM Check if running as admin
net session >nul 2>&1
if %errorLevel% NEQ 0 (
    echo ERROR: This script must be run as Administrator!
    echo Right-click and select "Run as administrator"
    pause
    exit /b 1
)

REM Set variables
set SERVICE_NAME=LlaneroLibrary
set DISPLAY_NAME=Llanero Library Management
set DESCRIPTION=Library Management System for tracking customers, sessions, and sales
set NSSM_PATH=C:\nssm\nssm-2.24\win64\nssm.exe
set APP_DIR=C:\llanero
set PYTHON_PATH=%APP_DIR%\venv\Scripts\python.exe
set SCRIPT_PATH=%APP_DIR%\deployment\windows\run_service.py

REM Check if NSSM exists
if not exist "%NSSM_PATH%" (
    echo ERROR: NSSM not found at %NSSM_PATH%
    echo Please install NSSM first. Download from: https://nssm.cc/
    pause
    exit /b 1
)

REM Check if Python venv exists
if not exist "%PYTHON_PATH%" (
    echo ERROR: Python virtual environment not found at %PYTHON_PATH%
    echo Please set up the application first.
    pause
    exit /b 1
)

REM Check if service already exists
sc query %SERVICE_NAME% >nul 2>&1
if %errorLevel% EQU 0 (
    echo Service %SERVICE_NAME% already exists.
    choice /C YN /M "Do you want to reinstall it"
    if errorlevel 2 goto :end
    echo Stopping and removing existing service...
    net stop %SERVICE_NAME% >nul 2>&1
    "%NSSM_PATH%" remove %SERVICE_NAME% confirm
    timeout /t 2 >nul
)

echo Installing %SERVICE_NAME% service...

REM Install the service
"%NSSM_PATH%" install %SERVICE_NAME% "%PYTHON_PATH%" "%SCRIPT_PATH%"

REM Configure service parameters
echo Configuring service parameters...

"%NSSM_PATH%" set %SERVICE_NAME% AppDirectory "%APP_DIR%"
"%NSSM_PATH%" set %SERVICE_NAME% DisplayName "%DISPLAY_NAME%"
"%NSSM_PATH%" set %SERVICE_NAME% Description "%DESCRIPTION%"

REM Set startup type to automatic
"%NSSM_PATH%" set %SERVICE_NAME% Start SERVICE_AUTO_START

REM Configure logging
"%NSSM_PATH%" set %SERVICE_NAME% AppStdout "%APP_DIR%\logs\service_stdout.log"
"%NSSM_PATH%" set %SERVICE_NAME% AppStderr "%APP_DIR%\logs\service_stderr.log"
"%NSSM_PATH%" set %SERVICE_NAME% AppStdoutCreationDisposition 2
"%NSSM_PATH%" set %SERVICE_NAME% AppStderrCreationDisposition 2
"%NSSM_PATH%" set %SERVICE_NAME% AppRotateFiles 1
"%NSSM_PATH%" set %SERVICE_NAME% AppRotateOnline 1
"%NSSM_PATH%" set %SERVICE_NAME% AppRotateBytes 10485760

REM Set environment variables
"%NSSM_PATH%" set %SERVICE_NAME% AppEnvironmentExtra FLASK_ENV=production

REM Configure restart behavior
"%NSSM_PATH%" set %SERVICE_NAME% AppThrottle 5000
"%NSSM_PATH%" set %SERVICE_NAME% AppExit Default Restart
"%NSSM_PATH%" set %SERVICE_NAME% AppRestartDelay 2000

REM Set dependencies (if SQL Server is used instead of SQLite)
REM "%NSSM_PATH%" set %SERVICE_NAME% DependOnService MSSQLSERVER

echo.
echo Service installation completed!
echo.

REM Start the service
choice /C YN /M "Do you want to start the service now"
if errorlevel 2 goto :skip_start

echo Starting %SERVICE_NAME% service...
net start %SERVICE_NAME%

if %errorLevel% EQU 0 (
    echo Service started successfully!
) else (
    echo ERROR: Failed to start service. Check logs at %APP_DIR%\logs\
)

:skip_start
echo.
echo Service Status:
sc query %SERVICE_NAME% | findstr "STATE"

echo.
echo To manage the service, use these commands:
echo   - Start:   net start %SERVICE_NAME%
echo   - Stop:    net stop %SERVICE_NAME%
echo   - Restart: net stop %SERVICE_NAME% ^&^& net start %SERVICE_NAME%
echo   - Status:  sc query %SERVICE_NAME%
echo   - Logs:    type "%APP_DIR%\logs\llanero_service.log"
echo.
echo Access the application at: http://localhost:8000
echo.

:end
pause
