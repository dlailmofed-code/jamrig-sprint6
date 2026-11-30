# jamrig — Windows x64 setup

## What the setup executable does

`jamrig-setup-x64.exe` installs the JAMRIG desktop app, its Python/PySide6 runtime, faster-whisper and FFmpeg/FFprobe. It then starts a required bilingual first-run setup before Inno Setup can report success. The setup checks disk space, detects Ollama, installs it from the official HTTPS endpoint only when needed, rejects an invalid or unexpected Authenticode signer, starts the local service, and waits for `http://127.0.0.1:11434/api/tags` to respond.

It then downloads and verifies these required local models:

- `deepseek-r1:8b` for planning and reasoning.
- `qwen3-vl:4b` for image and video scene analysis.
- `qwen2.5:3b` for translation and language tasks.
- Whisper `large-v3-turbo` weights in the CTranslate2 format.

The studio does not open and the installer does not report successful completion unless the API lists the three required Ollama tags, all four required Whisper files match their stored SHA-256 fingerprints, and `faster-whisper` loads the model from its local path. Whisper downloads use a longer network timeout and automatically retry transient interruptions up to four times, resuming partial files. Permanent HTTP errors are shown immediately; if transient failures persist, the setup dialog reports the final error and offers a retry. Completed models are detected and are not pulled again. A missing, incomplete, or hash-mismatched Whisper file causes setup to repair the local weights instead of allowing a first-transcription download.

The Whisper model is stored at `%LOCALAPPDATA%\jamrig\models\whisper\large-v3-turbo`. Ollama uses its actual `OLLAMA_MODELS` environment setting, or its per-user default under `%USERPROFILE%\.ollama\models`. Existing user data is not removed automatically.

## First-run requirements

- Windows 10 22H2 or Windows 11, x64.
- Internet access during setup. Model inference after setup runs locally.
- Sufficient free space on every involved drive. JAMRIG reads the model manifests and Hub file metadata before downloading, verifies reusable Ollama blobs by SHA-256, and adds a safety reserve. The Ollama application allowance is checked on its per-user `%LOCALAPPDATA%\Programs\Ollama` installation drive, separate from model storage. If space is short, the setup reports the affected path plus required and available space, stops before downloads, and offers a retry.
- The downloads are large and may take a long time on a slow connection. No AI models are included inside the setup executable.

The application can run Whisper on CUDA when available and falls back to CPU when CUDA initialization fails. CPU transcription may take longer. Windows speech voices for optional dubbing are supplied by Windows and are not included here.

## Build from source

On Windows 10/11 x64, install Python 3.11 x64 and Inno Setup 6. Then run PowerShell from the repository root:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
$env:JAMRIG_VERSION = "0.5.0-beta5"
.\installer\build_windows.ps1
```

The build runs Python tests, packages the default Whisper/faster-whisper dependencies, downloads FFmpeg/FFprobe with SHA-256 verification, builds the Inno Setup installer, and records `jamrig-setup-x64.exe.sha256`, `build-info.json`, and `build-windows.log` under `dist\installer`. If Inno Setup is unavailable, the build fails instead of claiming an installer was produced. `-SkipWhisper` is for a portable developer build only; it intentionally does not produce the all-in-one installer.

Expected output:

```text
dist\installer\jamrig-setup-x64.exe
dist\installer\jamrig-setup-x64.exe.sha256
dist\installer\build-info.json
dist\installer\build-windows.log
```

See [the Arabic first-run setup and troubleshooting guide](../docs/WINDOWS_FIRST_RUN_AR.md). Source users may still open **Manage local AI models** and choose individual downloads; only the packaged Windows installer makes the full setup mandatory.

## Download integrity and licenses

The GitHub Release page is the distribution source. Verify the setup file using PowerShell:

```powershell
Get-FileHash .\jamrig-setup-x64.exe -Algorithm SHA256
```

Compare the value with `jamrig-setup-x64.exe.sha256`. The JAMRIG setup itself is not commercially code-signed at present, so SHA-256 comparison does not replace a trusted publisher signature. Ollama's separately downloaded installer is Authenticode-validated before execution. Read `THIRD_PARTY_NOTICES.md` and each model's terms before redistribution or commercial use.
