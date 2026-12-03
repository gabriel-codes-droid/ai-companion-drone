# Creates the local git repo in this folder and pushes it to GitHub.
# Run by double-clicking push_to_github.bat (or: powershell -ExecutionPolicy Bypass -File push_to_github.ps1)
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
$Remote = "https://github.com/gabriel-codes-droid/ai-companion-drone.git"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Git is not installed. Install it with:  winget install --id Git.Git -e   (then run this again)" -ForegroundColor Red
    Read-Host "Press Enter to close"; exit 1
}
if (-not (git config --global user.name)) { git config --global user.name (Read-Host "Your name for git commits") }
if (-not (git config --global user.email)) { git config --global user.email (Read-Host "Your GitHub email") }
if (-not (Test-Path ".git")) { git init | Out-Null }
git add -A
git commit -m "Initial commit: AI companion drone (PCB-A sensor hub + 3D-printable drone model, CAD, renders)"
git branch -M main
if (git remote) { git remote set-url origin $Remote } else { git remote add origin $Remote }
Write-Host "Pushing to $Remote ... a GitHub sign-in window may open." -ForegroundColor Cyan
git push -u origin main
if ($LASTEXITCODE -eq 0) { Write-Host "Done: https://github.com/gabriel-codes-droid/ai-companion-drone" -ForegroundColor Green } else { Write-Host "Push failed - see the message above." -ForegroundColor Red }
Read-Host "Press Enter to close"
