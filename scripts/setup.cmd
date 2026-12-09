@echo off
rem Double-click to set up the project. Runs scripts\setup.ps1 and keeps the window open.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
echo.
pause
