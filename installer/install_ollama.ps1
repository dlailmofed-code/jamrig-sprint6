$ErrorActionPreference = 'Stop'
$InstallerUrl = 'https://ollama.com/download/OllamaSetup.exe'
$InstallerPath = Join-Path $env:TEMP 'jamrig-OllamaSetup.exe'

try {
  Write-Host 'Downloading Ollama from the official Ollama download host...' -ForegroundColor Cyan
  Invoke-WebRequest -Uri $InstallerUrl -OutFile $InstallerPath
  $signature = Get-AuthenticodeSignature -FilePath $InstallerPath
  if ($signature.Status -ne 'Valid') {
    throw "Ollama installer signature is not valid: $($signature.Status)."
  }
  if ($signature.SignerCertificate.Subject -notmatch 'Ollama') {
    throw "Unexpected Ollama installer signer: $($signature.SignerCertificate.Subject)."
  }
  Write-Host "Verified signed installer: $($signature.SignerCertificate.Subject)" -ForegroundColor Green
  $process = Start-Process -FilePath $InstallerPath -Wait -PassThru
  if ($process.ExitCode -ne 0) {
    throw "Ollama setup returned exit code $($process.ExitCode)."
  }
  Write-Host 'Ollama setup completed. Model weights remain optional and are downloaded only when selected in jamrig.' -ForegroundColor Green
}
catch {
  Write-Warning "Ollama was not installed by the optional setup step: $_"
  Write-Warning 'You can install it later from https://ollama.com/download/windows.'
}
finally {
  Remove-Item -Force $InstallerPath -ErrorAction SilentlyContinue
}
