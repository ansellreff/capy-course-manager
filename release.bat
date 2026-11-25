@echo off
rem Release: tests -> privacy check -> commit -> push to GitHub. Vercel then publishes it by itself.
rem Safety stops: failed tests, a private detail or a secret found. Usage: release.bat "what changed"
cd /d "%~dp0"
set "GIT=%~dp0.tools\git\cmd\git.exe"
set "GIT_CONFIG_GLOBAL=%~dp0.tools\gitconfig"
".venv\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests || (echo Tests failed: nothing was released. & exit /b 1)
".venv\Scripts\python.exe" scripts\check_private.py || (echo Privacy check failed: nothing was released. & exit /b 1)
"%GIT%" add -A || exit /b 1
"%GIT%" diff --cached --quiet && (echo Nothing new to release.) || ("%GIT%" commit -q -m "%~1" || exit /b 1)
"%GIT%" push -q origin main || (echo Push failed: check the internet connection or the GitHub sign-in. & exit /b 1)
echo Released. Vercel publishes it in about a minute.
