$ErrorActionPreference = "Stop"

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw "GitHub CLI is required. Install it with: winget install --id GitHub.cli"
}

gh auth status

$assets = @(
    "dist/quantumforge_laptop-1.0.0-py3-none-any.whl",
    "dist/quantumforge_laptop-1.0.0.tar.gz"
)

foreach ($asset in $assets) {
    if (-not (Test-Path $asset)) {
        throw "Missing release asset: $asset. Run: python -m build"
    }
}

gh release create v1.0.0 @assets `
  --repo chaabanetaha/quantumforge `
  --title "QuantumForge 1.0.0" `
  --notes-file RELEASE_NOTES.md `
  --verify-tag

Write-Host "GitHub release v1.0.0 created." -ForegroundColor Green
