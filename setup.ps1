# One-time setup on Windows. Run from the repo folder:  .\setup.ps1
$ErrorActionPreference = "Stop"
function Need($cmd, $hint) { if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { Write-Host "Missing: $cmd. Install it with: $hint" -ForegroundColor Yellow; $script:missing = $true } }
$missing = $false
Need "python" "winget install Python.Python.3.12"
Need "node"   "winget install OpenJS.NodeJS.LTS"
Need "ffmpeg" "winget install Gyan.FFmpeg"
if ($missing) { Write-Host "Install the missing tools, open a NEW PowerShell window, and run .\setup.ps1 again."; exit 1 }
if (-not (Test-Path ".venv")) { python -m venv .venv }
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m playwright install chromium
if (-not (Test-Path ".env")) { Copy-Item .env.example .env; Write-Host "Created .env. Open it and paste your ANTHROPIC_API_KEY." -ForegroundColor Cyan }
Write-Host "Setup done. Start the app with: .\run.ps1" -ForegroundColor Green
