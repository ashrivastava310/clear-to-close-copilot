@echo off
rem Double-click to start the app: installs any new packages, applies migrations, then starts backend (8000) and frontend (5173).
set ROOT=%~dp0..
start "CTC backend" cmd /k "cd /d %ROOT%\backend && .venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check -e .[dev,sqlserver] && .venv\Scripts\python.exe -m alembic upgrade head && .venv\Scripts\python.exe -m uvicorn clear_to_close.api.main:create_app --factory --reload --port 8000"
start "CTC frontend" cmd /k "cd /d %ROOT%\frontend && npm install --no-audit --no-fund --silent && npm run dev"
timeout /t 6 /nobreak >nul
start "" http://localhost:5173
