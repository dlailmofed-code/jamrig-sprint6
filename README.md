# AutoCut AI Studio

AutoCut AI Studio is a local-first video-processing project for Windows. The bilingual desktop app and CLI support local Ollama planning, optional faster-whisper transcription with automatic speech-language detection, scene analysis, three separately planned short edits, a bit-for-bit full-source copy, optional branding, silence detection, and platform-oriented exports.

> **Beta scope:** the Director now renders separate Hook, Promo and Story clips and preserves Full Original unchanged. Long-form keep/remove suggestions remain review-only and do not alter the full source. The gaming vertical format preserves the full gameplay frame over a blurred background, but does not yet track players or reframe around faces. Review captions and all AI suggestions before publishing. Model inference remains local through loopback Ollama; Windows packaging and clean-install behavior are not verified from this Linux development environment.

## Beta desktop app

Choose a video, output folder, platforms and resolution. Enable transcription to caption the actual spoken language (Arabic, English or mixed) without translating the speaker. Enable scene analysis for visual context, then enable Director to create and render three independent edits. Scene analysis requires the local `qwen3-vl:4b` model; text planning requires `deepseek-r1:8b`. Model weights are downloaded only when selected in Model Manager.

The optional logo and opening-jingle checkboxes let you select or disable each asset. They apply to short edits only. The jingle is a user-supplied audio file; the app does not generate new music yet. The full-original file remains unchanged. Keyword overlays are restricted to terms found in the transcript or scene evidence; the app does not promise search ranking or insert unrelated terms.

### Four outputs

- `*.promo_hook.mp4`: short, evidence-led opening hook.
- `*.promo.mp4`: standalone promotional edit with a truthful message.
- `*.story.mp4`: short narrative that retains necessary context and payoff.
- `*.full_original.<source extension>`: exact copy of the complete input file.

The three short edits use different, non-overlapping source intervals. Their target durations adapt to shorter inputs. Review `director_plan.json`, `four_output_plan.json`, and `processing_report.json` before publishing. See [docs/DIRECTOR_OUTPUTS_AR.md](docs/DIRECTOR_OUTPUTS_AR.md) for activation steps, category playbooks, CLI use and limitations.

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

To enable automatic speech-language captions, scene understanding and the four-output Director, install `faster-whisper`, install `deepseek-r1:8b`, and run:

```powershell
python -m app.cli process `
  --input "C:\Videos\gameplay.mp4" `
  --output-dir "C:\Videos\AutoCutOutput" `
  --platform youtube --transcribe --analyze-scenes --use-director `
  --profile Gaming --logo "C:\Brand\logo.png" --jingle "C:\Brand\intro.wav"
```

Remove `--logo` or `--jingle` to disable the respective asset. In the GUI, use their independent checkboxes and file buttons. Set `--profile Finance` or `--profile Business` for those categories; automatic detection also covers Technology, Education, Entertainment, Sports, Health, Travel and Food. Finance edits preserve risk/date context and do not turn commentary into buy/sell advice. Business edits retain figures and avoid turning one example into a general promise.

Whisper detects the dominant spoken language automatically. When transcript segments contain both Arabic and Latin-script speech, the report marks them as mixed, and captions keep the speaker's words as spoken. Automatic transcription can misrecognize accents, overlapping speech and game audio; review it before publication. YouTube recommends accurate, concise titles and relevant descriptions and warns against misleading metadata and repetitive automated content. Relevant wording may help discoverability, but Google/YouTube indexing and ranking are not guaranteed.

## Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The pipeline does not modify the source video. It writes a manifest and `processing_report.json` in the selected output folder. Silence removal is still used for platform exports, but it is not applied to Full Original.

## License

Project bootstrap code: MIT. Third-party libraries, FFmpeg builds, models, fonts, and assets retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
