@echo off
rem Makes the updated Excel copy (excel\exports\) from the app's data and checks it. Your original is never changed.
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\update_excel.py
pause
