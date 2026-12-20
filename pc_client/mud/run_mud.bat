@echo off
cd /d "%~dp0..\.."
"D:\software\python\python.exe" "pc_client\mud\app.py"
echo.
echo EXIT CODE: %ERRORLEVEL%
pause
