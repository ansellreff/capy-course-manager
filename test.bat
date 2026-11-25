@echo off
rem Runs all automatic tests (made-up test data only, never your real data).
cd /d "%~dp0"
".venv\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests
pause
