$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo

# Fixed upstream release and published SHA-256. Change both only after reviewing the new build's license.
$FfmpegVersion = '9.0.2'
$ArchiveUrl = 'https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.0.2-essentials_build.zip'
$ExpectedSha256 = '60f467265b1e312373dbcd92200c2618a74850f98d3d078e94296bb3fa2047ba'
$SourceCommit = 'https://github.com/FFmpeg/FFmpeg/commit/946fcce07b'

$VendorDir = Join-Path $Repo 'build\third_party\ffmpeg'
$Archive = Join-Path $VendorDir 'ffmpeg-9.0.2-essentials_build.zip'
$ExtractDir = Join-Path $VendorDir 'extracted'
$AppDir = Join-Path $Repo 'dist\AutoCutAIStudio'
$BundleBin = Join-Path $AppDir 'ffmpeg\bin'
$BundleLicenses = Join-Path $AppDir 'ffmpeg\licenses'
New-Item -ItemType Directory -Force -Path $VendorDir | Out-Null

if (-not (Test-Path $Archive)) {
  Write-Host "Downloading FFmpeg $FfmpegVersion Essentials from Gyan.dev..." -ForegroundColor Cyan
  Invoke-WebRequest -Uri $ArchiveUrl -OutFile $Archive
}

$ActualSha256 = (Get-FileHash -Path $Archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ActualSha256 -ne $ExpectedSha256) {
  Remove-Item -Force $Archive -ErrorAction SilentlyContinue
  throw "FFmpeg archive SHA-256 mismatch. Expected $ExpectedSha256; got $ActualSha256. The archive was removed."
}
Write-Host "FFmpeg archive SHA-256 verified: $ActualSha256" -ForegroundColor Green

Remove-Item -Recurse -Force $ExtractDir -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $ExtractDir | Out-Null
Expand-Archive -Path $Archive -DestinationPath $ExtractDir -Force

$FfmpegExe = Get-ChildItem -Path $ExtractDir -Filter 'ffmpeg.exe' -File -Recurse | Select-Object -First 1
$FfprobeExe = Get-ChildItem -Path $ExtractDir -Filter 'ffprobe.exe' -File -Recurse | Select-Object -First 1
if (-not $FfmpegExe -or -not $FfprobeExe) {
  throw 'The verified FFmpeg archive did not contain both ffmpeg.exe and ffprobe.exe.'
}

New-Item -ItemType Directory -Force -Path $BundleBin, $BundleLicenses | Out-Null
Copy-Item -Force $FfmpegExe.FullName (Join-Path $BundleBin 'ffmpeg.exe')
Copy-Item -Force $FfprobeExe.FullName (Join-Path $BundleBin 'ffprobe.exe')

# Preserve upstream notice/readme files when present in the downloaded distribution.
$LicenseDocs = Get-ChildItem -Path $ExtractDir -File -Recurse |
  Where-Object { $_.Name -match '^(LICENSE|COPYING|README)(\.|$|_)' }
foreach ($doc in $LicenseDocs) {
  $relativeDoc = $doc.FullName.Substring($ExtractDir.Length).TrimStart([char[]]@([char]92, [char]47))
  $safeName = $relativeDoc -replace '[\\/]', '_'
  Copy-Item -Force $doc.FullName (Join-Path $BundleLicenses $safeName)
}

$Metadata = @"
Bundled component: FFmpeg and FFprobe Windows Essentials build
Version: $FfmpegVersion
Provider: Gyan Doshi (gyan.dev)
Download: $ArchiveUrl
Archive SHA-256: $ActualSha256
Upstream FFmpeg source reference: $SourceCommit
License reported by provider for these static builds: GPLv3
This is a third-party executable bundle. See THIRD_PARTY_NOTICES.md and the provider's license notices.
"@
Set-Content -Path (Join-Path $AppDir 'ffmpeg\BUNDLE-INFO.txt') -Value $Metadata -Encoding UTF8

& (Join-Path $BundleBin 'ffmpeg.exe') -version | Select-Object -First 1
if ($LASTEXITCODE -ne 0) { throw 'Bundled ffmpeg.exe failed its version check.' }
& (Join-Path $BundleBin 'ffprobe.exe') -version | Select-Object -First 1
if ($LASTEXITCODE -ne 0) { throw 'Bundled ffprobe.exe failed its version check.' }
Write-Host 'FFmpeg and FFprobe are staged beside the app and will be included by Inno Setup.' -ForegroundColor Green
