from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Scene:
    index: int
    start: float
    end: float
    frame_path: str | None = None
    visual: dict | None = None


def _bin(name: str) -> str:
    value = shutil.which(name)
    if not value:
        raise RuntimeError(f"{name} was not found on PATH")
    return value


def detect_scene_boundaries(path: str | Path, threshold: float = 0.35) -> list[float]:
    """Return scene-change timestamps. Always includes 0; FFmpeg remains the source of truth."""
    ffmpeg = _bin("ffmpeg")
    command = [ffmpeg, "-hide_banner", "-i", str(path), "-vf", f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"]
    result = subprocess.run(command, capture_output=True, text=True)
    points = [0.0]
    points.extend(float(x) for x in re.findall(r"pts_time:([0-9.]+)", result.stderr))
    return sorted(set(round(x, 3) for x in points))


def build_scenes(duration: float, boundaries: list[float], min_seconds: float = 1.0) -> list[Scene]:
    points = sorted(set([0.0, duration, *[x for x in boundaries if 0.0 < x < duration]]))
    scenes: list[Scene] = []
    for start, end in zip(points, points[1:]):
        if end - start < min_seconds and scenes:
            scenes[-1].end = end
            continue
        scenes.append(Scene(len(scenes), start, end))
    return scenes


def extract_scene_frames(path: str | Path, scenes: list[Scene], output_dir: str | Path) -> list[Scene]:
    ffmpeg = _bin("ffmpeg")
    destination = Path(output_dir).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    for scene in scenes:
        middle = scene.start + max((scene.end - scene.start) / 2.0, 0.1)
        frame = destination / f"scene_{scene.index:04d}_{middle:.3f}.jpg"
        subprocess.run([ffmpeg, "-y", "-hide_banner", "-ss", f"{middle:.3f}", "-i", str(path), "-frames:v", "1", "-vf", "scale=768:-2", "-q:v", "3", str(frame)], check=True, capture_output=True)
        scene.frame_path = str(frame)
    return scenes


def scenes_to_json(scenes: list[Scene]) -> list[dict]:
    return [asdict(scene) for scene in scenes]
