@echo off
rem Release: tests -> privacy check -> save the version (commit) -> upload to GitHub when it is connected.
rem Safety stops: failed tests, a private detail or a secret found. Usage: release.bat "what changed"
rem GitHub not connected yet (owner, 27 Nov 2026: token later): the version is saved on this PC only.
cd /d "%~dp0"
set "GIT=%~dp0.tools\git\cmd\git.exe"
set "GIT_CONFIG_GLOBAL=%~dp0.tools\gitconfig"
".venv\Scripts\python.exe" -m pytest -q -p no:cacheprovider tests || (echo Tests failed: nothing was released. & exit /b 1)
".venv\Scripts\python.exe" scripts\check_private.py || (echo Privacy check failed: nothing was released. & exit /b 1)
"%GIT%" add -A || exit /b 1
"%GIT%" diff --cached --quiet && (echo Nothing new to save.) || ("%GIT%" commit -q -m "%~1" || exit /b 1)
"%GIT%" remote get-url origin >nul 2>nul || (echo Saved on this PC. Not uploaded: GitHub is not connected yet ^(github_signin.bat, when you want it^). & exit /b 0)
if not exist "%~dp0.tools\git-credentials" (echo Saved on this PC. Not uploaded: GitHub is not connected yet ^(github_signin.bat^). & exit /b 0)
"%GIT%" push -q origin main --tags || (echo Push failed: check the internet connection or the GitHub sign-in. & exit /b 1)
echo Released. Vercel publishes it in about a minute.
