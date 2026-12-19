@echo off
cd /d "%~dp0"
setlocal

echo == Route 2 - local private server ==

set "PORT=7900"
if not "%~1"=="" set "PORT=%~1"

set "PY=D:\software\python\python.exe"
if not exist "%PY%" set "PY=python.exe"

"%PY%" -c "import cryptography" >nul 2>&1
if errorlevel 1 (
    echo ERROR: no Python with cryptography found.
    echo Tried: %PY%
    echo Install: python -m pip install pycryptodome
    pause
    exit /b 1
)
echo Python: %PY%

echo -- Saving save snapshot --
"%PY%" fz_snapshot.py --tag "before-start"
if errorlevel 1 echo    WARNING: snapshot skipped, continuing.

echo -- Starting server 127.0.0.1:%PORT% --
echo    Stop: press Ctrl+C or close this window.
echo    Log: boot_log.txt
echo.

"%PY%" fz_boot_server.py --port %PORT% --no-relay

echo.
echo Server stopped.
pause
