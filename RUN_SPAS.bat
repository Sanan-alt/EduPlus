@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title SPAS - Flask Launcher
color 0E

echo =============================================================
echo   STUDENT PERFORMANCE ANALYTICS SYSTEM - FLASK EDITION
echo =============================================================

:: -------------------------------------------------------------
:: 1) Request Administrator rights. SQL/Mongo installation needs
::    elevation; existing installations are only inspected.
:: -------------------------------------------------------------
net session >nul 2>&1
if not "%errorlevel%"=="0" (
    echo [INFO] Administrator permission is required for prerequisite checks/installations.
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b 0
)

:: -------------------------------------------------------------
:: 2) Python check
:: -------------------------------------------------------------
where python >nul 2>nul
if errorlevel 1 (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('Python 3.10 or newer was not found in PATH. Please install Python and run SPAS again.','SPAS - Python Required','OK','Error') | Out-Null"
    exit /b 1
)

:: -------------------------------------------------------------
:: 3) Detect/install SQL Server Express + MongoDB BEFORE Python
::    dependencies/database initialization. If user says No,
::    startup stops here.
:: -------------------------------------------------------------
echo [1/4] Checking required database components...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\check_prerequisites.ps1"
set "DBCHECK=!errorlevel!"
if "!DBCHECK!"=="10" (echo [INFO] Offline file-storage mode selected. SPAS will run without SQL Server/MongoDB.)
if "!DBCHECK!"=="20" (echo [INFO] Installation declined. Offline file-storage mode selected.)
if "!DBCHECK!"=="21" (echo [INFO] winget unavailable. Offline file-storage mode selected.)
if "!DBCHECK!"=="22" (echo [INFO] Installation failed/rolled back. Offline file-storage mode selected.)
if "!DBCHECK!"=="23" (echo [INFO] Services not detected after installation. Offline file-storage mode selected.)
if not "!DBCHECK!"=="0" if not "!DBCHECK!"=="10" if not "!DBCHECK!"=="20" if not "!DBCHECK!"=="21" if not "!DBCHECK!"=="22" if not "!DBCHECK!"=="23" (echo [ERROR] Unexpected prerequisite code !DBCHECK!.&pause&exit /b !DBCHECK!)

:: -------------------------------------------------------------
:: 4) Python environment and requirements
:: -------------------------------------------------------------
if not exist ".venv\Scripts\python.exe" (
    echo [2/4] Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 (echo [ERROR] Could not create virtual environment.&pause&exit /b 2)
) else (
    echo [2/4] Python virtual environment already exists.
)

echo [3/4] Installing/updating Python requirements...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 (echo [ERROR] pip upgrade failed.&pause&exit /b 3)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo [ERROR] Python dependency installation failed.&echo Check internet connection and Python installation.&pause&exit /b 4)

:: -------------------------------------------------------------
:: 5) Create database/schema/demo data
:: -------------------------------------------------------------
echo [4/4] Preparing SPAS storage...
if "!DBCHECK!"=="0" (
echo.
echo =============================================================
echo   OPTIONAL DEMO DATA
echo =============================================================
echo 500 Students + 500 Faculty + 500 Admins
echo 500 Subjects + 500 Departments
choice /C YN /N /M "Do you want to install the 500-record demo dataset? [Y/N]: "
if errorlevel 2 (set "SPAS_SEED_DEMO=0" & echo [INFO] Demo data skipped.) else (set "SPAS_SEED_DEMO=1" & echo [INFO] Demo data will be installed.)
setx SPAS_SEED_DEMO "%SPAS_SEED_DEMO%" >nul 2>&1

    .venv\Scripts\python.exe scripts\setup.py
    if errorlevel 1 (echo [WARN] Database setup failed; Flask will use offline files until databases are available.)
) else (
    echo [INFO] SQL/Mongo not available or installation declined. Using automatic offline storage files.
)

echo [OK] Starting Flask...
REM Start from the project directory. The previous nested-quote command could
REM cause CMD to terminate before Python was launched, resulting in ERR_CONNECTION_REFUSED.
start "SPAS Flask Server" /D "%~dp0" cmd /k ".venv\Scripts\python.exe run.py"

echo [INFO] Waiting for Flask to become available...
set "READY="
for /L %%I in (1,1,30) do (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5000/' -TimeoutSec 1; if($r.StatusCode -ge 200 -and $r.StatusCode -lt 600){exit 0}else{exit 1} } catch { exit 1 }" >nul 2>&1
    if not errorlevel 1 (set "READY=1" & goto :server_ready)
    timeout /t 1 /nobreak >nul
)

if not defined READY (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('Flask did not start on http://127.0.0.1:5000. Check the SPAS Flask Server window for the Python error.','SPAS - Flask Startup Failed','OK','Error') | Out-Null"
    endlocal
    exit /b 6
)

:server_ready
echo [OK] Flask is running at http://127.0.0.1:5000
start "" "http://127.0.0.1:5000/"
endlocal
exit /b 0

:cancelled
echo [INFO] Offline mode enabled.
endlocal
exit /b 0
