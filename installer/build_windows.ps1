param([switch]$SkipWhisper)

$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo

Write-Host 'jamrig — Windows package builder' -ForegroundColor Cyan

$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
if (-not $PythonLauncher) {
  throw 'Python Launcher (py.exe) is required. Install 64-bit Python 3.11 from python.org and enable the Python Launcher.'
}
& py -3.11 --version
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 was not found. Install Python 3.11 x64 and retry.' }

if (-not (Test-Path '.venv\Scripts\python.exe')) {
  & py -3.11 -m venv .venv
}
$VenvPython = Join-Path $Repo '.venv\Scripts\python.exe'
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not update pip.' }
$InstallSpec = if ($SkipWhisper) { '.[tts]' } else { '.[whisper,tts]' }
& $VenvPython -m pip install -e $InstallSpec
if ($LASTEXITCODE -ne 0) { throw 'Could not install AutoCut and its runtime dependencies.' }
& $VenvPython -m pip install 'PyInstaller>=6.6,<7'
if ($LASTEXITCODE -ne 0) { throw 'Could not install PyInstaller.' }

Remove-Item -Recurse -Force 'build\jamrig' -ErrorAction SilentlyContinue
$PyInstallerArgs = @(
  '--noconfirm', '--clean', '--windowed', '--onedir',
  '--name', 'jamrig',
  '--paths', $Repo,
  '--collect-submodules', 'engine'
)
if (-not $SkipWhisper) {
  $PyInstallerArgs += @('--collect-all', 'faster_whisper', '--collect-all', 'ctranslate2', '--collect-all', 'av')
}
$PyInstallerArgs += @('--collect-all', 'pyttsx3', '--collect-all', 'comtypes')
$PyInstallerArgs += 'app\gui.py'
& $VenvPython -m PyInstaller @PyInstallerArgs
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

& (Join-Path $Repo 'installer\download_ffmpeg.ps1')
if ($LASTEXITCODE -ne 0) { throw 'FFmpeg download, checksum verification, or staging failed.' }

$IsccCandidates = @(
  (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
  (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'),
  (Get-Command ISCC.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue)
) | Where-Object { $_ -and (Test-Path $_) }

if ($IsccCandidates.Count -eq 0) {
  Write-Warning 'Inno Setup 6 was not found. The portable app is ready at dist\jamrig. Install Inno Setup 6, then run: & "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\AutoCutAIStudio.iss'
  exit 0
}

New-Item -ItemType Directory -Force -Path 'dist\installer' | Out-Null
& $IsccCandidates[0] 'installer\AutoCutAIStudio.iss'
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed.' }
Write-Host 'Windows installer created under dist\installer.' -ForegroundColor Green
Write-Host 'FFmpeg/FFprobe are bundled. Ollama and model weights remain separate local downloads.' -ForegroundColor Yellow
if ($SkipWhisper) { Write-Host 'This build omits faster-whisper. Use the default build for Arabic transcription support.' -ForegroundColor Yellow }
