from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def render_promo(input_path: str | Path, output_path: str | Path, start: float, end: float, width: int = 1080, height: int = 1920) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found on PATH")
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    duration = max(0.5, end - start)
    # Fill the vertical canvas with a deterministic center crop. A future
    # face-aware reframer can replace the crop position without changing the
    # rest of the export pipeline.
    vf = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}:(iw-{width})/2:(ih-{height})/2,format=yuv420p"
    command = [ffmpeg, "-y", "-hide_banner", "-ss", f"{start:.3f}", "-i", str(input_path), "-t", f"{duration:.3f}", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(output)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-4000:])
    return output
