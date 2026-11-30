from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class MediaInfo:
    path: str
    duration_seconds: float
    width: int
    height: int
    fps: float
    video_codec: str
    audio_codec: str | None
    format_name: str
    size_bytes: int
    audio_stream_count: int = 0


def _run_json(command: list[str]) -> dict:
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    return json.loads(completed.stdout)


def require_binary(name: str) -> str:
    resolved = shutil.which(name)
    if not resolved:
        raise RuntimeError(f"Required binary not found: {name}")
    return resolved


def _fps(rate: str | None) -> float:
    if not rate or rate in {"0/0", "N/A"}:
        return 0.0
    numerator, denominator = rate.split("/")
    return float(numerator) / float(denominator)


def probe_media(path: str | Path) -> MediaInfo:
    source = Path(path).expanduser().resolve()
    if not source.exists():
        raise FileNotFoundError(source)
    ffprobe = require_binary("ffprobe")
    payload = _run_json([
        ffprobe, "-v", "error", "-show_format", "-show_streams",
        "-of", "json", str(source)
    ])
    streams = payload.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video:
        raise ValueError("The input file has no video stream")
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    audio_stream_count = sum(1 for stream in streams if stream.get("codec_type") == "audio")
    fmt = payload.get("format", {})
    duration = float(fmt.get("duration") or video.get("duration") or 0.0)
    return MediaInfo(
        path=str(source),
        duration_seconds=duration,
        width=int(video.get("width") or 0),
        height=int(video.get("height") or 0),
        fps=_fps(video.get("r_frame_rate")),
        video_codec=str(video.get("codec_name") or "unknown"),
        audio_codec=(str(audio.get("codec_name")) if audio else None),
        format_name=str(fmt.get("format_name") or "unknown"),
        size_bytes=source.stat().st_size,
        audio_stream_count=audio_stream_count,
    )


def estimate_minutes(info: MediaInfo, resolution: str = "1080p", platforms: int = 1) -> tuple[float, float]:
    """Conservative first estimate; the running job replaces it with measured speed."""
    base = max(info.duration_seconds / 60.0, 1.0)
    resolution_factor = {"1080p": 1.0, "2k": 1.35, "4k": 2.4}.get(resolution.lower(), 1.0)
    platform_factor = 1.0 + max(platforms - 1, 0) * 0.25
    low = max(1.0, base * 0.45 * resolution_factor * platform_factor)
    high = max(low + 1.0, base * 1.5 * resolution_factor * platform_factor)
    return round(low, 1), round(high, 1)


def write_manifest(info: MediaInfo, output_dir: str | Path, resolution: str, platforms: list[str]) -> Path:
    destination = Path(output_dir).expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    low, high = estimate_minutes(info, resolution, len(platforms))
    manifest = {
        "status": "analyzed",
        "media": asdict(info),
        "request": {"resolution": resolution, "platforms": platforms},
        "estimated_minutes": {"low": low, "high": high},
        "next_stages": ["transcription", "scene_analysis", "director_plan", "render", "quality_check"],
    }
    path = destination / "processing_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
