@echo off
chcp 65001 >nul
rem Resolve the directory of this script (Unicode safe)
set "SCRIPT_DIR=%~dp0"
rem Full path to gui.py
set "GUI_PATH=%SCRIPT_DIR%gui_web.py"
rem Use PowerShell to start pythonw with the script
powershell -NoProfile -Command "Start-Process -FilePath 'pythonw' -ArgumentList \"\"%GUI_PATH%\"\" -WindowStyle Hidden"
exit /b 0
