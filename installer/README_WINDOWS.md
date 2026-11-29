# AutoCut AI Studio Beta — Windows packaging

## What the installer contains

The Windows build script downloads a pinned FFmpeg Essentials archive, verifies its SHA-256, extracts `ffmpeg.exe` and `ffprobe.exe` into `dist\AutoCutAIStudio\ffmpeg\bin`, and then Inno Setup copies that folder into the final installer. After installation, the app automatically adds the adjacent `ffmpeg\bin` directory to its process `PATH`; users do not need to install FFmpeg separately.

The pinned archive is [FFmpeg 9.0.2 Essentials for Windows](https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.0.2-essentials_build.zip). If automatic download is blocked, save it as:

```text
build\third_party\ffmpeg\ffmpeg-9.0.2-essentials_build.zip
```

Then rerun the build. The script checks the archive against the published SHA-256 and rejects any mismatch. The archive is a build input; it is not included in the source ZIP delivered to developers.

## Requirements on the build and target PCs

- Build on Windows 10/11 x64 with Python 3.11 x64 and Inno Setup 6.
- The installed app includes FFmpeg and FFprobe. The app is still local-first; the video processing pipeline runs on the user's PC.
- The default Windows build includes the `faster-whisper` runtime. Whisper model weights are not bundled; the app asks before first-use transcription may download weights. If CUDA cannot initialize, the adapter tries CPU int8 and records the fallback in transcript metadata.
- Ollama is a separate install from [ollama.com/download/windows](https://ollama.com/download/windows). Start its local service on `127.0.0.1:11434`; the app's Ollama client and visual analyzer reject non-loopback endpoints and explicit cloud model tags.
- The app offers optional, individually confirmed model downloads: `deepseek-r1:8b` (~5.2 GB) for local text planning and `qwen3-vl:4b` (~3.3 GB) for local frame analysis. Sizes are approximate and can change. Weights are not part of the installer; first download needs Internet and disk space. Inference then runs locally. On an 8 GB GPU, use stages sequentially rather than loading both models together.
- The DeepSeek Director output is currently an advisory `director_plan.json`; it can supply promo candidates, but story keep/remove ranges are not yet applied to the long-form render.

## Build a Windows installer

Run these commands in PowerShell from a clean checkout on Windows:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\installer\build_windows.ps1
```

The default script installs the app plus `faster-whisper`, builds the GUI with PyInstaller, downloads and verifies the pinned FFmpeg archive, stages the two required executables beside the app, then runs Inno Setup. To omit the transcription runtime and produce a lighter build, run `./installer/build_windows.ps1 -SkipWhisper` from PowerShell. The output is:

```text
dist\installer\AutoCut-AI-Studio-Beta-Setup-x64.exe
```

If Inno Setup is absent, the script still produces the portable app folder at `dist\AutoCutAIStudio`, but no installer EXE.

## License and redistribution warning

The selected Gyan Windows builds page reports its static builds are GPLv3. The Essentials archive includes `libx264`, which this application's renderer uses. The installer therefore bundles third-party GPL software and its license obligations are separate from the project's MIT license. The bundle records its version, source reference and SHA-256 in `ffmpeg\BUNDLE-INFO.txt`; preserve the upstream license notices and corresponding-source/build information before distributing the installer. Review the exact release terms with counsel for commercial or public distribution. See [FFmpeg's legal page](https://www.ffmpeg.org/legal.html) and [Gyan's build page](https://www.gyan.dev/ffmpeg/builds/).

## Testing expectations

After building, install on a clean Windows 10/11 x64 machine. Open the app and run **Check tools**; it should find the bundled binaries without a system FFmpeg installation. Then process a short video with audio, check that the MP4 plays, and confirm the input file remains unchanged. The current development environment is Linux, so this project does not claim that the Windows installer has been built or tested here.
