# Puts the project's own tools first, for THIS PowerShell window only (nothing in Windows changes).
# Use:  . .\env.ps1
$root = $PSScriptRoot
$env:PATH = "$root\.tools\git\cmd;$root\.venv\Scripts;$env:PATH"
$env:GIT_CONFIG_GLOBAL = "$root\.tools\gitconfig"        # git's "global" settings stay inside the project
$env:PIP_CACHE_DIR = "$root\.tools\pip-cache"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"
$env:PLAYWRIGHT_BROWSERS_PATH = "$root\.tools\ms-playwright"
