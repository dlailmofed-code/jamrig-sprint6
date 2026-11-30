from __future__ import annotations

import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any


def _voice_language(voice: Any) -> str:
    values = [str(getattr(voice, "id", "")), str(getattr(voice, "name", ""))]
    for language in getattr(voice, "languages", []) or []:
        if isinstance(language, bytes):
            values.append(language.decode("ascii", errors="ignore"))
        else:
            values.append(str(language))
    return " ".join(values).casefold()


def select_voice(voices: list[Any], language: str) -> Any | None:
    """Select a Windows speech voice matching Arabic or English locale/name metadata."""
    target = language.lower()
    markers = ("arabic", "ar-sa", "ar-eg", "ar-", "ar_") if target == "ar" else (
        "english", "en-us", "en-gb", "en-", "en_"
    )
    for voice in voices:
        description = _voice_language(voice)
        if any(marker in description for marker in markers):
            return voice
    return None


def available_voice(language: str) -> bool:
    if not sys.platform.startswith("win"):
        return False
    try:
        import pyttsx3

        engine = pyttsx3.init("sapi5")
        try:
            return select_voice(engine.getProperty("voices"), language) is not None
        finally:
            engine.stop()
    except Exception:
        return False


def synthesize_segments(
    transcript: list[dict[str, Any]],
    target_language: str,
    output_dir: str | Path,
) -> list[tuple[Path, float, float]]:
    """Synthesize translated rows with the matching installed Windows SAPI voice."""
    target = target_language.lower()
    if target not in {"ar", "en"}:
        raise ValueError("Dub language must be 'ar' or 'en'.")
    if not sys.platform.startswith("win"):
        raise RuntimeError("Speech dubbing currently requires Windows with an installed Arabic or English SAPI voice.")
    try:
        import pyttsx3
    except ImportError as exc:
        raise RuntimeError("The local text-to-speech runtime is missing. Reinstall the JAMRIG package.") from exc

    engine = pyttsx3.init("sapi5")
    voices = engine.getProperty("voices")
    voice = select_voice(voices, target)
    if voice is None:
        engine.stop()
        label = "Arabic" if target == "ar" else "English"
        raise RuntimeError(
            f"No {label} Windows speech voice is installed. Add the matching speech voice in Windows Settings, "
            "then restart JAMRIG and try again."
        )

    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    engine.setProperty("voice", voice.id)
    engine.setProperty("rate", 155)
    engine.setProperty("volume", 1.0)
    generated: list[tuple[Path, float, float]] = []
    try:
        for index, row in enumerate(transcript):
            text = str(row.get("text", "")).strip()
            try:
                start = float(row.get("start", 0))
                end = float(row.get("end", start))
            except (TypeError, ValueError):
                continue
            if not text or end <= start:
                continue
            target_path = root / f"speech_{index:05d}.wav"
            engine.save_to_file(text, str(target_path))
            engine.runAndWait()
            if not target_path.is_file() or target_path.stat().st_size < 44:
                raise RuntimeError(f"Windows speech synthesis failed for transcript segment {index + 1}.")
            generated.append((target_path, max(0.0, start), end))
    finally:
        engine.stop()
    return generated


def render_dubbed_source(
    input_path: str | Path,
    output_path: str | Path,
    speech_segments: list[tuple[Path, float, float]],
    duration: float,
    audio_plan: dict[str, Any] | None = None,
) -> Path:
    """Mix local translated speech over reduced original audio, without changing the video stream."""
    source = Path(input_path).resolve()
    output = Path(output_path).resolve()
    if not speech_segments:
        return source
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found on PATH")
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [ffmpeg, "-y", "-hide_banner", "-i", str(source)]
    for path, _start, _end in speech_segments:
        command.extend(["-i", str(Path(path).resolve())])

    source_gain = 0.28
    dub_gain = 1.0
    ducking = {"enabled": False, "attack_ms": 80, "release_ms": 350, "depth_db": -10.0}
    if audio_plan:
        from engine.audio_plan import gain_db_to_linear

        for track in audio_plan.get("tracks", []):
            if track.get("id") == "source_audio_0" and not track.get("muted", False):
                source_gain = gain_db_to_linear(track.get("gain_db", -11.0))
            elif track.get("kind") == "dub" and not track.get("muted", False):
                dub_gain = gain_db_to_linear(track.get("gain_db", -1.0))
        ducking = audio_plan.get("ducking", ducking)
    graph = [f"[0:a]volume={source_gain:.6f}[original]"]
    voice_labels = []
    for index, (path, start, end) in enumerate(speech_segments, start=1):
        label = f"voice{index - 1}"
        delay_ms = max(0, int(round(start * 1000)))
        available = max(0.1, end - start)
        try:
            with wave.open(str(path), "rb") as wav_file:
                speech_duration = wav_file.getnframes() / max(1, wav_file.getframerate())
        except (OSError, wave.Error):
            speech_duration = available
        tempo_filters = []
        tempo = max(1.0, speech_duration / available)
        while tempo > 2.0:
            tempo_filters.append("atempo=2.0")
            tempo /= 2.0
        if tempo > 1.02:
            tempo_filters.append(f"atempo={tempo:.4f}")
        tempo_filters.append(f"atrim=duration={available:.3f}")
        tempo_filters.extend([f"adelay={delay_ms}|{delay_ms}", f"volume={dub_gain:.6f}"])
        graph.append(f"[{index}:a]{','.join(tempo_filters)}[{label}]")
        voice_labels.append(f"[{label}]")
    graph.append(f"{''.join(voice_labels)}amix=inputs={len(voice_labels)}:duration=longest:normalize=0[voices]")
    mix_source = "original"
    if ducking.get("enabled"):
        attack = max(1, min(1000, int(ducking.get("attack_ms", 80))))
        release = max(10, min(5000, int(ducking.get("release_ms", 350))))
        depth = float(ducking.get("depth_db", -10.0))
        # sidechaincompress is intentionally applied to the whole source mix; it cannot isolate game audio.
        ratio = max(2.0, min(20.0, abs(depth) / 2.0))
        graph.append(f"[original][voices]sidechaincompress=threshold=0.03:ratio={ratio:.2f}:attack={attack}:release={release}[ducked]")
        mix_source = "ducked"
    graph.append(f"[{mix_source}][voices]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]")
    command.extend([
        "-filter_complex", ";".join(graph),
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{max(0.1, duration):.3f}", "-movflags", "+faststart", str(output),
    ])
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-4000:])
    return output
