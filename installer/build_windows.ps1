param([switch]$SkipWhisper)

$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo
New-Item -ItemType Directory -Force -Path 'dist\installer' | Out-Null
$TranscriptPath = Join-Path $Repo 'dist\installer\build-windows.log'
Start-Transcript -Path $TranscriptPath -Append | Out-Null

try {
  Write-Host 'jamrig — Windows x64 package builder' -ForegroundColor Cyan

  $PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
  if (-not $PythonLauncher) {
    throw 'Python Launcher (py.exe) is required. Install 64-bit Python 3.11 from python.org and enable the Python Launcher.'
  }
  & py -3.11 --version
  if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 was not found. Install Python 3.11 x64 and retry.' }

  if (-not (Test-Path '.venv\Scripts\python.exe')) {
    & py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python 3.11 virtual environment.' }
  }
  $VenvPython = Join-Path $Repo '.venv\Scripts\python.exe'
  & $VenvPython -c "import struct,sys; print('Python',sys.version); assert struct.calcsize('P') == 8, 'Python x64 is required'"
  if ($LASTEXITCODE -ne 0) { throw 'The selected Python runtime is not a valid 64-bit interpreter.' }
  & $VenvPython -m pip install --upgrade pip
  if ($LASTEXITCODE -ne 0) { throw 'Could not update pip.' }

  if ($SkipWhisper) {
    $InstallSpec = '.[tts]'
  } else {
    $InstallSpec = '.[whisper,tts]'
  }
  & $VenvPython -m pip install -e $InstallSpec
  if ($LASTEXITCODE -ne 0) { throw 'Could not install JAMRIG and runtime dependencies.' }
  & $VenvPython -m pip install -r requirements-dev.txt
  if ($LASTEXITCODE -ne 0) { throw 'Could not install build and test dependencies.' }

  Write-Host 'Running Python tests before packaging...' -ForegroundColor Cyan
  & $VenvPython -m pytest -q
  if ($LASTEXITCODE -ne 0) { throw 'Python tests failed; refusing to package.' }

  Remove-Item -Recurse -Force 'build\jamrig' -ErrorAction SilentlyContinue
  Remove-Item -Recurse -Force 'dist\jamrig' -ErrorAction SilentlyContinue
  $PyInstallerArgs = @(
    '--noconfirm', '--clean', '--windowed', '--onedir',
    '--name', 'jamrig',
    '--paths', $Repo,
    '--collect-submodules', 'engine',
    '--add-data', "$Repo\configs;configs"
  )
  if (-not $SkipWhisper) {
    $PyInstallerArgs += @(
      '--collect-all', 'faster_whisper', '--collect-all', 'ctranslate2', '--collect-all', 'av',
      '--collect-all', 'huggingface_hub'
    )
  }
  $PyInstallerArgs += @('--collect-all', 'pyttsx3', '--collect-all', 'comtypes', 'app\gui.py')
  & $VenvPython -m PyInstaller @PyInstallerArgs
  if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

  & (Join-Path $Repo 'installer\download_ffmpeg.ps1')
  if ($LASTEXITCODE -ne 0) { throw 'FFmpeg download, checksum verification, or staging failed.' }

  if ($SkipWhisper) {
    Write-Warning 'This portable build omits the required Whisper runtime. No all-in-one installer will be generated.'
    return
  }

  $IsccCandidates = @(
    (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
    (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'),
    (Get-Command ISCC.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue)
  ) | Where-Object { $_ -and (Test-Path $_) }
  if ($IsccCandidates.Count -eq 0) {
    throw 'Inno Setup 6 was not found. Install it before building the required jamrig-setup-x64.exe.'
  }

  & $IsccCandidates[0] 'installer\AutoCutAIStudio.iss'
  if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed with exit code $LASTEXITCODE." }
  $InstallerPath = Join-Path $Repo 'dist\installer\jamrig-setup-x64.exe'
  if (-not (Test-Path -LiteralPath $InstallerPath -PathType Leaf)) {
    throw 'Inno Setup returned success but did not create dist\installer\jamrig-setup-x64.exe.'
  }
  $File = Get-Item -LiteralPath $InstallerPath
  $Hash = (Get-FileHash -LiteralPath $InstallerPath -Algorithm SHA256).Hash.ToLowerInvariant()
  "$Hash  jamrig-setup-x64.exe" | Set-Content ("$InstallerPath.sha256") -Encoding ascii
  [ordered]@{
    file = 'jamrig-setup-x64.exe'
    size_bytes = $File.Length
    sha256 = $Hash
    architecture = 'x64'
    python = '3.11'
    created_utc = [DateTime]::UtcNow.ToString('o')
    tests = 'passed'
  } | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $Repo 'dist\installer\build-info.json') -Encoding utf8
  Write-Host "Installer: $InstallerPath" -ForegroundColor Green
  Write-Host "Size: $($File.Length) bytes" -ForegroundColor Green
  Write-Host "SHA256: $Hash" -ForegroundColor Green
  Write-Host "Build log: $TranscriptPath" -ForegroundColor Green
}
catch {
  Write-Error "Windows build failed: $_"
  exit 1
}
finally {
  Stop-Transcript | Out-Null
}
