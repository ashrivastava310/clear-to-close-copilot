@echo off
rem Double-click before a rehearsal: restores the same synthetic demo data, retrains, re-scores,
rem then warms up the running app (start it first). Synthetic data only; your .env is untouched.
cd /d %~dp0..\backend
.venv\Scripts\python.exe -m clear_to_close.cli.generate_data --reset || goto :failed
.venv\Scripts\python.exe -m clear_to_close.cli.train_models || goto :failed
.venv\Scripts\python.exe -m clear_to_close.cli.warm_demo || goto :failed
echo.
echo Demo data restored and warmed up.
pause
exit /b 0
:failed
echo.
echo Demo reset stopped: see the message above.
pause
exit /b 1
