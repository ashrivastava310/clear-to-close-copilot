@echo off
rem Double-click shortly before presenting (app running): fills the caches so every screen and
rem risk explanation opens instantly. Keeps the current data.
cd /d %~dp0..\backend
.venv\Scripts\python.exe -m clear_to_close.cli.warm_demo
pause
