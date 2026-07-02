@echo off
chcp 65001 >nul
rem Check for admin rights
net session >nul 2>&1
if %errorLevel% == 0 (
    goto :start_app
) else (
    powershell -Command "Start-Process -FilePath '%~dpnx0' -Verb RunAs"
    exit /b
)

:start_app
cd /d "%~dp0"
rem Terminate previous instances
taskkill /F /IM pythonw.exe >nul 2>&1
powershell -Command "Get-Process pythonw -ErrorAction SilentlyContinue | Stop-Process -Force" >nul 2>&1
start "" pythonw gui_web.py
exit /b
