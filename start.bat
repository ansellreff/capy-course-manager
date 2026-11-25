@echo off
rem Starts Capy Course Manager on this PC only (http://127.0.0.1:5055). Close this window to stop it.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The project's Python folder .venv is missing. Ask Claude to run the setup again.
  pause
  exit /b 1
)
start "" http://127.0.0.1:5055
".venv\Scripts\python.exe" app.py
pause
