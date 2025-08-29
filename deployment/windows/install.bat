@echo off
REM Llanero Library Management System - Windows Installation Script
REM Complete installation and setup for Windows 11

echo ================================================================================
echo                    Llanero Library Management System
echo                       Windows Installation Script
echo ================================================================================
echo.

REM Check if running as admin
net session >nul 2>&1
if %errorLevel% NEQ 0 (
    echo ERROR: This script must be run as Administrator!
    echo Please right-click and select "Run as administrator"
    pause
    exit /b 1
)

REM Set installation directory
set INSTALL_DIR=C:\llanero
set CURRENT_DIR=%~dp0
set PROJECT_ROOT=%CURRENT_DIR%..\..\

echo Installation will proceed with the following settings:
echo   - Installation directory: %INSTALL_DIR%
echo   - Python version: 3.11 or higher required
echo.
echo This script will:
echo   1. Check prerequisites
echo   2. Copy application files
echo   3. Setup Python virtual environment
echo   4. Install dependencies
echo   5. Initialize database
echo   6. Install as Windows service
echo   7. Setup automated backups
echo   8. Configure monitoring
echo.
pause

REM Step 1: Check prerequisites
echo.
echo [1/8] Checking prerequisites...
echo.

REM Check Python
python --version >nul 2>&1
if %errorLevel% NEQ 0 (
    echo ERROR: Python not found!
    echo Please install Python 3.11 or higher from https://www.python.org
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

REM Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Found Python version: %PYTHON_VERSION%

REM Check Git (optional but recommended)
git --version >nul 2>&1
if %errorLevel% NEQ 0 (
    echo WARNING: Git not found. Version control will not be available.
) else (
    echo Found Git installation
)

REM Step 2: Create installation directory
echo.
echo [2/8] Creating installation directory...
if exist "%INSTALL_DIR%" (
    echo WARNING: %INSTALL_DIR% already exists.
    choice /C YN /M "Do you want to continue and overwrite"
    if errorlevel 2 exit /b 1
)

mkdir "%INSTALL_DIR%" 2>nul
cd /d "%INSTALL_DIR%"

REM Copy application files
echo Copying application files...
xcopy "%PROJECT_ROOT%*" "%INSTALL_DIR%\" /E /I /Y /EXCLUDE:%CURRENT_DIR%exclude.txt 2>nul
if not exist "%CURRENT_DIR%exclude.txt" (
    REM Create default exclude file
    (
    echo \venv\
    echo \__pycache__\
    echo \.git\
    echo \instance\
    echo \logs\
    echo *.pyc
    echo .env
    ) > "%TEMP%\exclude.txt"
    xcopy "%PROJECT_ROOT%*" "%INSTALL_DIR%\" /E /I /Y /EXCLUDE:%TEMP%\exclude.txt
    del "%TEMP%\exclude.txt"
)

REM Step 3: Create virtual environment
echo.
echo [3/8] Creating Python virtual environment...
python -m venv venv
if %errorLevel% NEQ 0 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Step 4: Install dependencies
echo.
echo [4/8] Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install waitress  REM Production WSGI server for Windows

if %errorLevel% NEQ 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

REM Step 5: Setup environment
echo.
echo [5/8] Setting up environment...

REM Copy production environment template
if exist "%INSTALL_DIR%\deployment\windows\env.production.template" (
    copy "%INSTALL_DIR%\deployment\windows\env.production.template" "%INSTALL_DIR%\.env"
) else (
    REM Create basic .env file
    (
    echo FLASK_APP=run.py
    echo FLASK_ENV=production
    echo SECRET_KEY=change-this-to-a-random-secret-key
    echo DATABASE_URL=sqlite:///instance/llanero.db
    echo LIBRARY_NAME=Llanero Library
    ) > "%INSTALL_DIR%\.env"
)

echo.
echo IMPORTANT: Please edit the .env file to set your configuration
notepad "%INSTALL_DIR%\.env"

REM Initialize database
echo.
echo Initializing database...
set FLASK_APP=run.py
set FLASK_ENV=production
flask init-db

if %errorLevel% NEQ 0 (
    echo ERROR: Failed to initialize database
    pause
    exit /b 1
)

REM Optional: Add sample data
choice /C YN /M "Do you want to add sample data for testing"
if errorlevel 1 (
    flask sample-data
)

REM Step 6: Install Windows Service
echo.
echo [6/8] Installing Windows Service...

REM First check if NSSM is installed
if not exist "C:\nssm\nssm-2.24\win64\nssm.exe" (
    echo.
    echo NSSM (Non-Sucking Service Manager) is required but not found.
    echo.
    choice /C YN /M "Do you want to download and install NSSM now"
    if errorlevel 1 (
        echo Downloading NSSM...
        powershell -Command "Invoke-WebRequest -Uri 'https://nssm.cc/release/nssm-2.24.zip' -OutFile '%TEMP%\nssm.zip'"
        powershell -Command "Expand-Archive -Path '%TEMP%\nssm.zip' -DestinationPath 'C:\nssm' -Force"
        del "%TEMP%\nssm.zip"
    ) else (
        echo Skipping service installation. You can run install_service.bat later.
        goto :skip_service
    )
)

call "%INSTALL_DIR%\deployment\windows\install_service.bat"

:skip_service

REM Step 7: Setup automated backups
echo.
echo [7/8] Setting up automated backups...
call "%INSTALL_DIR%\deployment\windows\setup_backup.bat"

REM Step 8: Setup monitoring
echo.
echo [8/8] Setting up health monitoring...
call "%INSTALL_DIR%\deployment\windows\setup_monitoring.bat"

REM Create start menu shortcuts
echo.
echo Creating Start Menu shortcuts...
set START_MENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Llanero Library

mkdir "%START_MENU%" 2>nul

REM Application shortcut
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%START_MENU%\Llanero Library.lnk'); $s.TargetPath = 'http://localhost:8000'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,14'; $s.Save()"

REM Service control shortcuts
set SERVICE_START=%INSTALL_DIR%\start_service.bat
(
echo @echo off
echo net start LlaneroLibrary
echo pause
) > "%SERVICE_START%"

set SERVICE_STOP=%INSTALL_DIR%\stop_service.bat
(
echo @echo off
echo net stop LlaneroLibrary
echo pause
) > "%SERVICE_STOP%"

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%START_MENU%\Start Service.lnk'); $s.TargetPath = '%SERVICE_START%'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,137'; $s.Save()"
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%START_MENU%\Stop Service.lnk'); $s.TargetPath = '%SERVICE_STOP%'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,131'; $s.Save()"

REM Create README
(
echo Llanero Library Management System
echo =================================
echo.
echo Installation completed successfully!
echo.
echo Access the application:
echo   - Local: http://localhost:8000
echo   - Network: http://[YOUR-IP]:8000
echo.
echo Default ports:
echo   - Web Application: 8000
echo   - Database: SQLite (file-based)
echo.
echo Service Management:
echo   - Start: net start LlaneroLibrary
echo   - Stop: net stop LlaneroLibrary
echo   - Status: sc query LlaneroLibrary
echo.
echo Important Files:
echo   - Configuration: %INSTALL_DIR%\.env
echo   - Database: %INSTALL_DIR%\instance\llanero.db
echo   - Logs: %INSTALL_DIR%\logs\
echo   - Backups: %INSTALL_DIR%\backups\
echo.
echo For support, check the logs or run health check.
) > "%INSTALL_DIR%\README.txt"

REM Open README
notepad "%INSTALL_DIR%\README.txt"

echo.
echo ================================================================================
echo                         Installation Complete!
echo ================================================================================
echo.
echo Llanero Library Management System has been successfully installed.
echo.
echo The application should now be running as a Windows service.
echo Access it at: http://localhost:8000
echo.
echo Desktop shortcuts have been created for:
echo   - Health monitoring
echo   - Backup management
echo   - Service control
echo.
echo For configuration changes, edit: %INSTALL_DIR%\.env
echo Then restart the service: net stop LlaneroLibrary ^&^& net start LlaneroLibrary
echo.

REM Open application in browser
choice /C YN /M "Do you want to open the application now"
if errorlevel 1 (
    start http://localhost:8000
)

echo.
pause
