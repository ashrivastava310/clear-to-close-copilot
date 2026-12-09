@echo off
rem Double-click to start the backend (port 8000) and frontend (port 5173) in two windows.
set ROOT=%~dp0..
start "CTC backend" cmd /k "cd /d %ROOT%\backend && .venv\Scripts\python.exe -m uvicorn clear_to_close.api.main:create_app --factory --reload --port 8000"
start "CTC frontend" cmd /k "cd /d %ROOT%\frontend && npm run dev"
timeout /t 6 /nobreak >nul
start "" http://localhost:5173
