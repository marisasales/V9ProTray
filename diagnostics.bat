@echo off
title V9ProTray Diagnostics
chcp 65001 >nul
"%~dp0.venv\Scripts\python.exe" "%~dp0probe.py" %*
echo.
pause
