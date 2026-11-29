from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def _escape_filter_path(path: str | Path) -> str:
    return str(Path(path).resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def _subtitle_filter(path: str | Path, style: str) -> str:
    return f"subtitles='{_escape_filter_path(path)}':force_style='{style}'"


def render_promo(
    input_path: str | Path,
    output_path: str | Path,
    start: float,
    end: float,
    width: int = 1080,
    height: int = 1920,
    *,
    captions_path: str | Path | None = None,
    overlay_path: str | Path | None = None,
    logo_path: str | Path | None = None,
    jingle_path: str | Path | None = None,
    preserve_full_frame: bool = False,
) -> Path:
    """Render a short edit with optional captions, branding and safe vertical reframing."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found on PATH")
    if end <= start:
        raise ValueError("Promo end must be after start")
    for label, path in (("logo", logo_path), ("jingle", jingle_path)):
        if path and not Path(path).is_file():
            raise FileNotFoundError(f"Configured {label} file does not exist: {path}")
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    duration = end - start
    graph: list[str] = []
    if preserve_full_frame:
        # Keep the whole landscape gameplay/HUD visible; use a blurred duplicate only as fill.
        graph.extend([
            "[0:v]split=2[bg][fg]",
            f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},boxblur=22:2[blurred]",
            f"[fg]scale={width}:{height}:force_original_aspect_ratio=decrease[fit]",
            "[blurred][fit]overlay=(W-w)/2:(H-h)/2[framed]",
        ])
        base_label = "framed"
        video_filters = ["format=yuv420p"]
    else:
        base_label = "base"
        video_filters = [
            f"scale={width}:{height}:force_original_aspect_ratio=increase",
            f"crop={width}:{height}:(iw-{width})/2:(ih-{height})/2",
            "format=yuv420p",
        ]
    if captions_path and Path(captions_path).is_file():
        video_filters.append(_subtitle_filter(
            captions_path,
            "FontName=Arial,FontSize=17,PrimaryColour=&H00FFFFFF,OutlineColour=&H00101010,"
            "BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=115",
        ))
    if overlay_path and Path(overlay_path).is_file():
        video_filters.append(_subtitle_filter(
            overlay_path,
            "FontName=Arial,FontSize=23,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00101010,"
            "BorderStyle=3,Outline=1,Shadow=0,Alignment=8,MarginV=150",
        ))
    graph.append(f"[0:v]{','.join(video_filters)}[vbase]" if not preserve_full_frame else f"[{base_label}]{','.join(video_filters)}[vbase]")

    command = ["-y", "-hide_banner", "-ss", f"{start:.3f}", "-i", str(input_path)]
    logo_index = None
    jingle_index = None
    next_index = 1
    if logo_path:
        command += ["-loop", "1", "-i", str(Path(logo_path).resolve())]
        logo_index = next_index
        next_index += 1
    if jingle_path:
        command += ["-i", str(Path(jingle_path).resolve())]
        jingle_index = next_index

    if logo_index is not None:
        logo_width = max(120, min(260, width // 5))
        graph.append(f"[{logo_index}:v]scale={logo_width}:-1[logo]")
        graph.append("[vbase][logo]overlay=x=W-w-48:y=72:shortest=1,format=yuv420p[vout]")
    else:
        graph.append("[vbase]null,format=yuv420p[vout]")
    if jingle_index is not None:
        graph.append(
            f"[{jingle_index}:a]atrim=start=0:duration=0.9,asetpts=PTS-STARTPTS,"
            "volume=0.18,afade=t=out:st=0.55:d=0.35[jingle]"
        )
        graph.append("[0:a][jingle]amix=inputs=2:duration=first:dropout_transition=0[aout]")
        audio_map = ["-map", "[aout]"]
    else:
        audio_map = ["-map", "0:a?"]

    command = [shutil.which("ffmpeg") or "ffmpeg", *command]
    command += [
        "-t", f"{duration:.3f}",
        "-filter_complex", ";".join(graph),
        "-map", "[vout]", *audio_map,
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
        str(output),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-4000:])
    return output
