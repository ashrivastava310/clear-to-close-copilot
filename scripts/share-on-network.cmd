@echo off
rem Share the app with teammates on the same network or VPN (no internet exposure).
rem Start the backend first (VS Code task "backend: run API" or scripts\start-dev.cmd) and keep it running.
setlocal
cd /d "%~dp0..\frontend"
echo Building the app for sharing...
set "VITE_API_BASE_URL=/"
call npm run build
if errorlevel 1 goto :fail
echo.
echo Send teammates the "Network" address shown below (the one that matches your VPN or Wi-Fi).
echo Keep this window open. Press Ctrl+C to stop sharing.
echo.
call npx vite preview --host 0.0.0.0
goto :eof
:fail
echo Build failed. Fix the error above and run this again.
pause
