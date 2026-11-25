# Opens a SEPARATE Edge window for the reference study.
# Its profile lives inside the project (.tools\edge-study-profile), so the owner's normal
# Edge, bookmarks and logins are not touched. The debugging port listens on 127.0.0.1 only.
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$profileDir = Join-Path $root ".tools\edge-study-profile"
Start-Process -FilePath $edge -ArgumentList @(
    "--user-data-dir=`"$profileDir`"",
    "--remote-debugging-address=127.0.0.1",
    "--remote-debugging-port=9222",
    "--no-first-run",
    "--no-default-browser-check",
    "--window-size=1280,900",
    "about:blank"
)
