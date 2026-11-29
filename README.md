# AutoCut AI Studio

AutoCut AI Studio is a local-only video-processing project for Windows. The Beta includes a bilingual desktop GUI (Arabic/English), a command-line interface, local Ollama model management, optional Arabic transcription, scene analysis, advisory Director planning, silence detection/removal, and platform-oriented MP4 exports.

> **Beta scope:** this is not yet the final autonomous editor. Director keep/remove ranges are advisory only; full story-aware long-form cutting, professional RTL caption styling, advanced effects, automatic quality repair, phone control, and Windows clean-install validation remain incomplete. Model inference is restricted to Ollama on loopback; missing local models produce a marked fallback or warning.

## Beta desktop app

The GUI lets you choose a video, output folder, platforms and resolution, then launches processing in a background worker. Model Manager checks local Ollama and offers individually confirmed downloads for DeepSeek R1 8B and Qwen3-VL 4B; model weights are not bundled. The optional DeepSeek Director can select promo candidates and writes `director_plan.json`, but does not apply story cuts to the long-form output. The app asks before overwriting known output files. The percentage is a stage milestone, not a live FFmpeg frame-level estimate.

### Windows packaging

See [installer/README_WINDOWS.md](installer/README_WINDOWS.md). The default build runs on Windows 10/11 x64 with Python 3.11, PyInstaller and Inno Setup 6. It includes the `faster-whisper` runtime, downloads a pinned FFmpeg Essentials archive, verifies its SHA-256, and includes `ffmpeg.exe` and `ffprobe.exe` in the installer. Whisper and Ollama model weights remain separate local downloads; Ollama itself is installed separately. This selected FFmpeg binary build is GPLv3; read [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) before redistribution. Run `installer/build_windows.ps1` on Windows to produce an installer; this project has not built or tested the Windows package in its Linux development environment.

### Run from source

Requirements: Python 3.11+, FFmpeg and FFprobe on `PATH`. Install the optional local Whisper runtime with the package extra:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[whisper]"
python -m app.gui
```

Install Ollama from [ollama.com/download/windows](https://ollama.com/download/windows), start its local service, then use **Manage local AI models** in the app. The first model pull needs Internet and disk space; inference runs on the computer. The app blocks non-loopback Ollama URLs and explicit cloud model tags. On an 8 GB GPU, use one AI stage at a time.

To run the CLI:

```powershell
python -m app.cli doctor
python -m app.cli analyze --input "C:\Videos\raw.mp4" --output-dir "C:\Videos\AutoCutOutput"
python -m app.cli process --input "C:\Videos\raw.mp4" --output-dir "C:\Videos\AutoCutOutput" --platform youtube --resolution 1080p
```

To analyze scenes and render up to three vertical promotional clips, enable the option in the GUI or use:

```powershell
python -m app.cli process --input "C:\Videos\raw.mp4" --output-dir "C:\Videos\AutoCutOutput" --analyze-scenes --shorts-count 3
```

To additionally create an advisory Director plan using local DeepSeek (after installing `deepseek-r1:8b`):

```powershell
python -m app.cli process --input "C:\Videos\raw.mp4" --output-dir "C:\Videos\AutoCutOutput" --analyze-scenes --use-director --vision-base-url "http://127.0.0.1:11434" --vision-model "qwen3-vl:4b"
```

Arabic transcription uses local `faster-whisper` (`large-v3-turbo` by default). The GUI confirms before first-use model weights may download. Weight files and licenses are separate from the app. If CUDA initialization fails, the adapter tries CPU int8 and records the fallback. The actual Ollama models have not yet been benchmarked on the target Windows/RTX system.

## Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The pipeline does not modify the source video. It writes a manifest and a `processing_report.json` in the selected output folder. Review output videos before publishing: automatic silence removal can cut pauses that matter to the speaker.

## License

Project bootstrap code: MIT. Third-party libraries, FFmpeg builds, models, fonts, and assets retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
