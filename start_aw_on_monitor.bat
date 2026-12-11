@echo off
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "tools\launch_on_monitor.ps1" %*
pause
