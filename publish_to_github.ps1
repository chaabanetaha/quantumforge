$ErrorActionPreference = "Stop"

$RepoUrl = "https://github.com/chaabanetaha/quantumforge.git"

Write-Host "QuantumForge 1.0 GitHub publisher" -ForegroundColor Cyan
Write-Host "Target: $RepoUrl" -ForegroundColor DarkCyan

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Git is not installed or is not available in PATH. Install Git for Windows first."
}

if (Get-Command gh -ErrorAction SilentlyContinue) {
    gh auth status 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "GitHub authentication is required. A browser login will open." -ForegroundColor Yellow
        gh auth login --hostname github.com --git-protocol https --web
    }
    gh auth setup-git
} else {
    Write-Host "GitHub CLI was not found. Git may ask you to authenticate in a browser during push." -ForegroundColor Yellow
}

$currentRemote = git remote get-url origin 2>$null
if ($LASTEXITCODE -eq 0) {
    git remote set-url origin $RepoUrl
} else {
    git remote add origin $RepoUrl
}

Write-Host "Pushing main branch..." -ForegroundColor Cyan
git push -u origin main

Write-Host "Pushing v1.0.0 tag..." -ForegroundColor Cyan
git push origin v1.0.0

Write-Host "Repository published successfully." -ForegroundColor Green
Write-Host "Next: open https://github.com/chaabanetaha/quantumforge/actions and wait for CI." -ForegroundColor Green
