from __future__ import annotations

import shutil
import subprocess


REQUIRED_ENCODERS = {"libx264", "aac"}
REQUIRED_FILTERS = {
    "afade", "alimiter", "amix", "asetpts", "atrim", "boxblur", "concat",
    "crop", "format", "loudnorm", "overlay", "pad", "scale", "silencedetect",
    "split", "subtitles", "trim", "volume",
}


def _listed_names(output: str, section: str) -> set[str]:
    found: set[str] = set()
    for line in output.splitlines():
        columns = line.split()
        if len(columns) < 2:
            continue
        flags = columns[0]
        if section == "filters" and len(flags) == 3:
            found.add(columns[1])
        elif section == "encoders" and len(flags) == 6 and any(char in flags for char in "VAS"):
            found.add(columns[1])
    return found


def ffmpeg_preflight() -> None:
    """Ensure the installed FFmpeg build can execute the app's required renders."""
    missing_binaries = [name for name in ("ffmpeg", "ffprobe") if not shutil.which(name)]
    if missing_binaries:
        raise RuntimeError(
            "تعذر بدء المعالجة: لم يتم العثور على " + " و".join(missing_binaries)
            + ". ثبّت إصدار FFmpeg الكامل، وأضف مجلد bin إلى PATH، ثم أعد تشغيل JAMRIG."
        )
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    try:
        encoder_result = subprocess.run(
            [ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True,
            timeout=15, check=True,
        )
        filter_result = subprocess.run(
            [ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True,
            timeout=15, check=True,
        )
        subprocess.run([ffprobe, "-hide_banner", "-version"], capture_output=True, text=True, timeout=15, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(
            "تعذر فحص FFmpeg/FFprobe. أعد تثبيت إصدار FFmpeg الكامل وأعد تشغيل JAMRIG. "
            f"التفاصيل: {exc}"
        ) from exc
    encoders = _listed_names(encoder_result.stdout + encoder_result.stderr, "encoders")
    filters = _listed_names(filter_result.stdout + filter_result.stderr, "filters")
    missing_encoders = sorted(REQUIRED_ENCODERS - encoders)
    missing_filters = sorted(REQUIRED_FILTERS - filters)
    problems = []
    if missing_encoders:
        problems.append("الترميزات المطلوبة غير متوفرة: " + ", ".join(missing_encoders))
    if missing_filters:
        problems.append("الفلاتر المطلوبة غير متوفرة: " + ", ".join(missing_filters))
    if problems:
        raise RuntimeError(
            "نسخة FFmpeg الحالية لا تدعم متطلبات JAMRIG: " + "; ".join(problems)
            + ". ثبّت إصدار FFmpeg كاملًا يتضمن libx264 وAAC وlibass، وأضف مجلد bin إلى PATH."
        )
