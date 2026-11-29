# Implementation status

## Working bootstrap and Beta desktop app

- Media probe via FFprobe and command-line `doctor` check.
- Configurable input/output, platform profiles, runtime estimate, and JSON processing manifest.
- Silence detection/removal and platform MP4 outputs (YouTube, TikTok, Facebook, Instagram).
- Local-only Ollama client on loopback, cloud-tag rejection, optional downloads for `deepseek-r1:8b` and `qwen3-vl:4b`, explicit consent, progress, and an estimated free-space check. Model weights are not bundled.
- Local Ollama vision analysis of sampled frames with safe fallback; remote vision endpoints are rejected.
- Optional Arabic `faster-whisper` runtime is included in the default Windows packaging build; model weights download separately on first use, CUDA initialization falls back to CPU int8, and inference objects are released before later model stages.
- Validated advisory Director JSON using local DeepSeek. Valid promo candidates can replace heuristic promo selections; long-form keep/remove ranges remain review-only and are not applied to rendering.
- Bilingual PySide6 desktop GUI (Arabic/English), background processing worker, stage-milestone progress, output folder selection, tool checks, and overwrite warning.
- Windows build script downloads a pinned FFmpeg Essentials archive, verifies SHA-256, stages `ffmpeg.exe` and `ffprobe.exe` beside the application, and then includes them with Inno Setup.
- `python -m compileall -q app engine tests`, GUI/pipeline/model boundary tests, and `git diff --check` pass in Linux. Current suite: 19 tests (`pytest -q`: 19 passed). Windows packaging and target-GPU model runs are not verified.

## Beta limitations and next gates

1. Build and smoke-test the packaged app on clean Windows 10/11 x64. Not verified from the current Linux environment.
2. The bundled Gyan FFmpeg build is GPLv3; retain third-party license notices and corresponding-source/build information before redistribution.
3. Director ranges are advisory only; transcript-aware long-form decisions, safe EDL application, and advanced effects are not implemented.
4. Professional RTL caption styling and bundled licensed Arabic fonts are not implemented.
5. No actual Ollama model has been run in this Linux sandbox or measured on the target RTX 4060 Ti; fallback and actual-model behavior still require Windows/RTX verification.
6. Quality review/repair loop, phone control, and advanced automatic reframe/thumbnail/intro/outro remain future work.

Do not describe the Beta as a complete autonomous video editor or a Windows-tested release until its Windows build and clean-machine test pass.
