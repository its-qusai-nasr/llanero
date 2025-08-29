@echo off
REM Setup Automated Backups for Llanero Library Management
REM This script configures Windows Task Scheduler for daily backups

echo ========================================
echo Llanero Automated Backup Setup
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
set TASK_NAME=LlaneroBackup
set APP_DIR=C:\llanero
set PYTHON_PATH=%APP_DIR%\venv\Scripts\python.exe
set BACKUP_SCRIPT=%APP_DIR%\deployment\windows\backup_manager.py
set BACKUP_TIME=02:00

REM Check if python exists
if not exist "%PYTHON_PATH%" (
    echo ERROR: Python virtual environment not found at %PYTHON_PATH%
    pause
    exit /b 1
)

REM Delete existing task if it exists
schtasks /query /tn "%TASK_NAME%" >nul 2>&1
if %errorLevel% EQU 0 (
    echo Removing existing backup task...
    schtasks /delete /tn "%TASK_NAME%" /f
)

echo Creating backup configuration...

REM Create backup configuration file
set CONFIG_FILE=%APP_DIR%\deployment\windows\backup_config.json
(
echo {
echo   "backup_path": "C:\\llanero\\backups",
echo   "retention_days": 30,
echo   "compression": true,
echo   "include_logs": true,
echo   "include_uploads": true,
echo   "database_path": "C:\\llanero\\instance\\llanero.db",
echo   "backup_time": "02:00",
echo   "max_backup_size_mb": 1000,
echo   "cloud_backup": {
echo     "enabled": false,
echo     "provider": "google_drive",
echo     "folder_id": ""
echo   }
echo }
) > "%CONFIG_FILE%"

echo Creating backup directories...
mkdir "C:\llanero\backups" 2>nul

echo Creating scheduled task for daily backups at %BACKUP_TIME%...

REM Create the scheduled task
schtasks /create /tn "%TASK_NAME%" /tr "\"%PYTHON_PATH%\" \"%BACKUP_SCRIPT%\" backup --config \"%CONFIG_FILE%\"" /sc daily /st %BACKUP_TIME% /ru SYSTEM /rl highest /f

if %errorLevel% EQU 0 (
    echo Backup task created successfully!
) else (
    echo ERROR: Failed to create scheduled task
    pause
    exit /b 1
)

REM Create manual backup script
set MANUAL_BACKUP=%APP_DIR%\backup_now.bat
(
echo @echo off
echo echo Starting manual backup...
echo "%PYTHON_PATH%" "%BACKUP_SCRIPT%" backup --config "%CONFIG_FILE%"
echo pause
) > "%MANUAL_BACKUP%"

echo.
echo Creating backup management shortcuts...

REM Create desktop shortcuts
set DESKTOP=%USERPROFILE%\Desktop

REM Backup Now shortcut
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESKTOP%\Llanero - Backup Now.lnk'); $s.TargetPath = '%MANUAL_BACKUP%'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,145'; $s.Save()"

REM View Backups shortcut
set VIEW_BACKUPS=%APP_DIR%\view_backups.bat
(
echo @echo off
echo explorer "C:\llanero\backups"
) > "%VIEW_BACKUPS%"

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESKTOP%\Llanero - View Backups.lnk'); $s.TargetPath = '%VIEW_BACKUPS%'; $s.IconLocation = '%SystemRoot%\System32\SHELL32.dll,126'; $s.Save()"

echo.
echo ========================================
echo Backup Setup Complete!
echo ========================================
echo.
echo Automated backups will run daily at %BACKUP_TIME%
echo Backups will be stored in: C:\llanero\backups
echo Backups older than 30 days will be automatically deleted
echo.
echo Shortcuts created on desktop:
echo   - "Llanero - Backup Now" : Run manual backup
echo   - "Llanero - View Backups" : Open backup folder
echo.
echo To manage backups from command line:
echo   - List backups:    %PYTHON_PATH% %BACKUP_SCRIPT% list
echo   - Manual backup:   %PYTHON_PATH% %BACKUP_SCRIPT% backup
echo   - Restore backup:  %PYTHON_PATH% %BACKUP_SCRIPT% restore --backup-file [filename]
echo   - Cleanup old:     %PYTHON_PATH% %BACKUP_SCRIPT% cleanup
echo.
echo To modify backup settings, edit: %CONFIG_FILE%
echo.

REM Test backup
choice /C YN /M "Do you want to run a test backup now"
if errorlevel 2 goto :end

echo.
echo Running test backup...
"%PYTHON_PATH%" "%BACKUP_SCRIPT%" backup --config "%CONFIG_FILE%"

if %errorLevel% EQU 0 (
    echo Test backup completed successfully!
    explorer "C:\llanero\backups"
) else (
    echo Test backup failed. Check logs for details.
)

:end
pause
