@echo off
if exist "%~dp0dist\V9ProTray\V9ProTray.exe" (
    start "" "%~dp0dist\V9ProTray\V9ProTray.exe"
) else (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0run_tray.py"
)
