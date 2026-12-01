from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from core.processes import run_managed


@dataclass(frozen=True)
class Silence:
    start: float
    end: float


def _bin(name: str) -> str:
    value = shutil.which(name)
    if not value:
        raise RuntimeError(f"{name} was not found on PATH")
    return value


def detect_silences(path: str | Path, noise_db: str = "-35dB", min_duration: float = 0.55) -> list[Silence]:
    ffmpeg = _bin("ffmpeg")
    command = [ffmpeg, "-hide_banner", "-i", str(path), "-af", f"silencedetect=noise={noise_db}:d={min_duration}", "-f", "null", "-"]
    result = run_managed(command)
    text = result.stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", text)]
    return [Silence(start, end) for start, end in zip(starts, ends) if end > start]


def _escape_filter_path(path: str | Path) -> str:
    value = str(Path(path).resolve()).replace("\\", "/")
    return "".join("\\" + char if char in ":'[],;" else char for char in value)


def _run(command: list[str]) -> None:
    completed = run_managed(command)
    if completed.returncode:
        raise RuntimeError(completed.stderr[-4000:])


def _keep_ranges(duration: float, silences: list[Silence], padding: float = 0.08) -> list[tuple[float, float]]:
    ranges: list[tuple[float, float]] = []
    cursor = 0.0
    for silence in silences:
        start = max(cursor, silence.start - padding)
        if start > cursor + 0.03:
            ranges.append((cursor, start))
        cursor = min(duration, silence.end + padding)
    if cursor < duration - 0.03:
        ranges.append((cursor, duration))
    return [(a, b) for a, b in ranges if b - a > 0.03]


def render_without_silence(input_path: str | Path, output_path: str | Path, duration: float, silences: list[Silence], padding: float = 0.08, *, has_audio: bool = True) -> Path:
    """Cut detected silence, or make a video-only clean render when audio is absent."""
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if not has_audio:
        ffmpeg = _bin("ffmpeg")
        _run([ffmpeg, "-y", "-hide_banner", "-i", str(input_path), "-vf", "format=yuv420p", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-movflags", "+faststart", str(output)])
        return output
    ranges = _keep_ranges(duration, silences, padding)
    if not ranges:
        raise RuntimeError("Silence detector removed the whole video")
    if len(ranges) == 1 and ranges[0][0] <= 0.01 and ranges[0][1] >= duration - 0.01:
        return render_clean_copy(input_path, output)
    parts: list[str] = []
    for index, (start, end) in enumerate(ranges):
        parts.append(f"[0:v]trim=start={start:.3f}:end={end:.3f},setpts=PTS-STARTPTS[v{index}]")
        parts.append(f"[0:a]atrim=start={start:.3f}:end={end:.3f},asetpts=PTS-STARTPTS[a{index}]")
    concat_inputs = "".join(f"[v{i}][a{i}]" for i in range(len(ranges)))
    parts.append(f"{concat_inputs}concat=n={len(ranges)}:v=1:a=1[outv][outa]")
    ffmpeg = _bin("ffmpeg")
    _run([
        ffmpeg, "-y", "-hide_banner", "-i", str(input_path),
        "-filter_complex", ";".join(parts), "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(output)
    ])
    return output


def render_platform(input_path: str | Path, output_path: str | Path, width: int, height: int, fps: float | None = None, subtitle_path: str | Path | None = None, logo_path: str | Path | None = None) -> Path:
    """Render a platform-safe MP4. The source is never modified."""
    ffmpeg = _bin("ffmpeg")
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    vf = [f"scale={width}:{height}:force_original_aspect_ratio=decrease", f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black"]
    if subtitle_path:
        vf.append(f"subtitles='{_escape_filter_path(subtitle_path)}'")
    command = [ffmpeg, "-y", "-hide_banner", "-i", str(input_path)]
    command += ["-vf", ",".join(vf), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    if fps:
        command += ["-r", str(round(fps, 3))]
    command += ["-movflags", "+faststart", str(output)]
    _run(command)
    return output


def render_clean_copy(input_path: str | Path, output_path: str | Path, subtitles: str | Path | None = None) -> Path:
    """Conservative render with audio loudness normalization; source remains untouched."""
    ffmpeg = _bin("ffmpeg")
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    _run([ffmpeg, "-y", "-hide_banner", "-i", str(input_path), "-vf", "format=yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(output)])
    return output
