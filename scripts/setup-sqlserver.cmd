@echo off
rem Double-click to move the project database to SQL Server LocalDB (checks first, asks before changing anything).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup-sqlserver.ps1"
echo.
pause
