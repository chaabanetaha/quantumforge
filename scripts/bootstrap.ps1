$ErrorActionPreference = "Stop"

$Python = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
& $Python -m venv .venv
$VenvPython = Join-Path $PWD ".venv\Scripts\python.exe"

& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install --default-timeout=180 --retries 10 -e ".[web,atoms]"

Write-Host "QuantumForge installed without requiring PowerShell activation." -ForegroundColor Green
Write-Host "Run the terminal UI:" -ForegroundColor Cyan
Write-Host "  .\.venv\Scripts\qforge.exe demo-ui"
Write-Host "Run the Web Studio:" -ForegroundColor Cyan
Write-Host "  .\.venv\Scripts\qforge-ui.exe"
