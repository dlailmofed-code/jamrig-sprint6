from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _probe(path: str | Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe was not found on PATH")
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    return json.loads(result.stdout or "{}")


def check_video(
    path: str | Path,
    expected_width: int | None = None,
    expected_height: int | None = None,
    *,
    require_audio: bool = True,
) -> dict[str, Any]:
    target = Path(path)
    result: dict[str, Any] = {
        "path": str(target),
        "exists": target.exists(),
        "readable": False,
        "has_video": False,
        "has_audio": False,
        "width": None,
        "height": None,
        "duration_seconds": None,
        "ok": False,
        "errors": [],
    }
    if not target.exists() or target.stat().st_size == 0:
        result["errors"].append("file_missing_or_empty")
        return result
    try:
        metadata = _probe(target)
        streams = metadata.get("streams", [])
        video = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
        audio = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
        result["readable"] = True
        result["has_video"] = video is not None
        result["has_audio"] = audio is not None
        if video:
            result["width"] = video.get("width")
            result["height"] = video.get("height")
        fmt = metadata.get("format", {})
        try:
            result["duration_seconds"] = float(fmt.get("duration"))
        except (TypeError, ValueError):
            result["duration_seconds"] = None
        if not result["has_video"]:
            result["errors"].append("missing_video_stream")
        if require_audio and not result["has_audio"]:
            result["errors"].append("missing_audio_stream")
        if result["duration_seconds"] is None or result["duration_seconds"] <= 0:
            result["errors"].append("invalid_duration")
        if expected_width is not None and result["width"] != expected_width:
            result["errors"].append(f"unexpected_width:{result['width']}!= {expected_width}")
        if expected_height is not None and result["height"] != expected_height:
            result["errors"].append(f"unexpected_height:{result['height']}!= {expected_height}")
    except Exception as exc:
        result["errors"].append(f"probe_failed:{type(exc).__name__}:{exc}")
    result["ok"] = result["readable"] and not result["errors"]
    return result


def check_outputs(
    outputs: dict[str, str],
    expected_dimensions: dict[str, tuple[int, int]] | None = None,
    require_audio: bool = True,
) -> dict[str, Any]:
    expected_dimensions = expected_dimensions or {}
    checks: dict[str, Any] = {}
    for name, path in outputs.items():
        width, height = expected_dimensions.get(name, (None, None))
        checks[name] = check_video(path, width, height, require_audio=require_audio)
    return {"ok": all(item["ok"] for item in checks.values()), "outputs": checks}
