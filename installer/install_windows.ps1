$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo

Write-Host 'AutoCut AI Studio Beta — source setup' -ForegroundColor Cyan
Write-Host 'This script prepares the source/developer environment. For a packaged installer, run installer\build_windows.ps1.' -ForegroundColor Yellow

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
  throw 'Python Launcher and Python 3.11 x64 are required. Install Python from https://www.python.org/downloads/windows/.'
}
& py -3.11 --version
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 was not found.' }

if (-not (Test-Path '.venv\Scripts\python.exe')) {
  & py -3.11 -m venv .venv
}
$VenvPython = Join-Path $Repo '.venv\Scripts\python.exe'
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not update pip.' }
& $VenvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Could not install the application dependencies.' }

if (-not (Test-Path 'configs\config.json')) {
  Copy-Item 'configs\config.example.json' 'configs\config.json'
}

$Missing = @('ffmpeg', 'ffprobe') | Where-Object { -not (Get-Command $_ -ErrorAction SilentlyContinue) }
if ($Missing.Count -gt 0) {
  Write-Warning "Missing tools: $($Missing -join ', '). Install FFmpeg/FFprobe and add them to PATH."
} else {
  Write-Host 'FFmpeg and FFprobe found.' -ForegroundColor Green
}

Write-Host 'Source setup complete. Launch with: .\.venv\Scripts\python.exe -m app.gui' -ForegroundColor Green
