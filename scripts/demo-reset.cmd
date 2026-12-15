@echo off
rem Double-click on the morning of a rehearsal or the demo: rebuilds the synthetic demo data
rem around today (same orders and people, today's dates), retrains, re-scores, then warms up the
rem running app (start it first). Synthetic data only; your .env is untouched.
cd /d %~dp0..\backend
.venv\Scripts\python.exe -m clear_to_close.cli.generate_data --reset || goto :failed
.venv\Scripts\python.exe -m clear_to_close.cli.train_models || goto :failed
.venv\Scripts\python.exe -m clear_to_close.cli.warm_demo || goto :failed
echo.
echo Demo data refreshed for today and warmed up.
pause
exit /b 0
:failed
echo.
echo Demo reset stopped: see the message above.
pause
exit /b 1
