$ErrorActionPreference = 'Stop'
$InstallerUrl = 'https://ollama.com/download/OllamaSetup.exe'
$InstallerPath = Join-Path $env:TEMP ("jamrig-OllamaSetup-{0}.exe" -f [guid]::NewGuid().ToString('N'))
$AllowedPublishers = @('Ollama', 'Ollama, Inc.', 'Ollama Inc.')

try {
  if (-not $InstallerUrl.StartsWith('https://', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Refusing to download Ollama from a non-HTTPS URL.'
  }

  Write-Host 'Downloading the official Ollama Windows installer over HTTPS...' -ForegroundColor Cyan
  Invoke-WebRequest -Uri $InstallerUrl -OutFile $InstallerPath -UseBasicParsing
  if (-not (Test-Path -LiteralPath $InstallerPath -PathType Leaf)) {
    throw 'The Ollama installer download did not create a file.'
  }
  $download = Get-Item -LiteralPath $InstallerPath
  if ($download.Length -lt 1MB) {
    throw "The Ollama installer is unexpectedly small ($($download.Length) bytes)."
  }

  $signature = Get-AuthenticodeSignature -FilePath $InstallerPath
  if ($signature.Status -ne 'Valid' -or -not $signature.SignerCertificate) {
    throw "Ollama installer Authenticode verification failed: $($signature.Status)."
  }
  $publisher = $signature.SignerCertificate.GetNameInfo(
    [System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName,
    $false
  ).Trim()
  if ($AllowedPublishers -notcontains $publisher) {
    throw "Unexpected Ollama installer signer '$publisher'. Refusing to run the file."
  }
  $company = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($InstallerPath).CompanyName.Trim()
  if ($company -and $AllowedPublishers -notcontains $company) {
    throw "Unexpected Ollama installer company metadata '$company'. Refusing to run the file."
  }
  Write-Host "Verified valid Authenticode signature from '$publisher'." -ForegroundColor Green

  # Ollama's official installer is per-user and may show its own progress UI.
  # Keep it interactive; this setup process waits for its actual exit code.
  $process = Start-Process -FilePath $InstallerPath -Wait -PassThru
  if ($process.ExitCode -ne 0) {
    throw "Ollama setup returned exit code $($process.ExitCode)."
  }

  $installed = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'),
    (Join-Path $env:ProgramFiles 'Ollama\ollama.exe')
  ) | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) }
  if ($installed.Count -eq 0 -and -not (Get-Command ollama.exe -ErrorAction SilentlyContinue)) {
    throw 'The installer exited successfully, but ollama.exe could not be found.'
  }
  Write-Host 'Ollama installed. JAMRIG will now wait for its local API before downloading models.' -ForegroundColor Green
}
catch {
  Write-Error "Ollama installation failed: $_"
  exit 1
}
finally {
  Remove-Item -LiteralPath $InstallerPath -Force -ErrorAction SilentlyContinue
}
