@echo off
rem One-time: connect this project to GitHub and upload it (the sign-in stays inside the project).
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\github_signin.py
pause
