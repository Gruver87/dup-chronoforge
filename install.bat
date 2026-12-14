@echo off
REM ChronoForge — one-click Windows install (pip path)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install_windows.ps1" %*
exit /b %ERRORLEVEL%
