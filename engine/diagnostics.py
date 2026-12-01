from __future__ import annotations

import locale
import re
import shutil
import subprocess


REQUIRED_ENCODERS = {"libx264", "aac"}
REQUIRED_FILTERS = {
    "afade", "alimiter", "amix", "asetpts", "atrim", "boxblur", "concat",
    "crop", "format", "loudnorm", "overlay", "pad", "scale", "silencedetect",
    "split", "subtitles", "trim", "volume",
}


def _decode_output(output: str | bytes | None) -> str:
    if output is None:
        return ""
    if isinstance(output, str):
        return output
    encodings = ["utf-8-sig", locale.getpreferredencoding(False)]
    for encoding in dict.fromkeys(encodings):
        try:
            return output.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
    return output.decode("utf-8", errors="replace")


def _combined_output(result: object) -> str:
    stdout = _decode_output(getattr(result, "stdout", None))
    stderr = _decode_output(getattr(result, "stderr", None))
    return "\n".join(part for part in (stdout, stderr) if part)


def _query_details(ffmpeg: str, executable: str, result: object | None = None,
                   error: BaseException | None = None) -> str:
    source = result if result is not None else error
    output = _combined_output(source) if source is not None else ""
    return_code = getattr(source, "returncode", None) if source is not None else None
    if return_code is None:
        return_code = "غير متاح"
    preview = repr(output[:200]) if output else "(فارغ)"
    return (
        f"مسار FFmpeg المستخدم: {ffmpeg}; الملف المستدعى: {executable}; "
        f"رمز الخروج: {return_code}; بداية الخرج (أول 200 محرف): {preview}"
    )


def _listed_names(output: str | bytes, section: str) -> set[str]:
    text = _decode_output(output)
    found: set[str] = set()
    for line in text.splitlines():
        columns = line.split()
        if len(columns) < 2:
            continue
        flags = columns[0]
        if section == "encoders" and len(flags) == 6 and any(char in flags for char in "VAS"):
            found.add(columns[1])
    return found


def _parse_filter_listing(output: str | bytes) -> tuple[set[str], bool]:
    """Return exact required filter-name tokens and whether any table row parsed."""
    found: set[str] = set()
    parseable = False
    for line in _decode_output(output).splitlines():
        columns = line.split()
        # FFmpeg's filter flags have varied across builds. The name is the exact
        # token immediately before the input/output direction (for example V->V).
        direction_index = next(
            (index for index, token in enumerate(columns) if "->" in token), None
        )
        if direction_index is None or direction_index == 0:
            continue
        name = columns[direction_index - 1]
        if not re.fullmatch(r"[A-Za-z0-9_]+", name):
            continue
        parseable = True
        if name in REQUIRED_FILTERS:
            found.add(name)
    return found, parseable


def _run_query(command: list[str], ffmpeg: str, purpose: str) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(command, capture_output=True, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(
            f"تعذر الاستعلام عن FFmpeg ({purpose}). "
            + _query_details(ffmpeg, command[0], error=exc)
        ) from exc
    if result.returncode != 0:
        raise RuntimeError(
            f"تعذر الاستعلام عن FFmpeg ({purpose}). "
            + _query_details(ffmpeg, command[0], result=result)
        )
    return result


def ffmpeg_preflight() -> None:
    """Ensure the installed FFmpeg build can execute the app's required renders."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    missing_binaries = [
        name for name, path in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe)) if not path
    ]
    if missing_binaries:
        raise RuntimeError(
            "تعذر بدء المعالجة: لم يتم العثور على " + " و".join(missing_binaries)
            + ". ثبّت إصدار FFmpeg الكامل، وأضف مجلد bin إلى PATH، ثم أعد تشغيل JAMRIG."
        )
    encoder_result = _run_query(
        [ffmpeg, "-hide_banner", "-encoders"], ffmpeg, "قائمة الترميزات"
    )
    filter_result = _run_query(
        [ffmpeg, "-hide_banner", "-filters"], ffmpeg, "قائمة الفلاتر"
    )
    _run_query([ffprobe, "-hide_banner", "-version"], ffmpeg, "فحص FFprobe")

    encoder_output = _combined_output(encoder_result)
    filter_output = _combined_output(filter_result)
    encoders = _listed_names(encoder_output, "encoders")
    filters, filters_parseable = _parse_filter_listing(filter_output)
    if not filters_parseable:
        raise RuntimeError(
            "تعذر الاستعلام عن FFmpeg: خرج قائمة الفلاتر فارغ أو غير قابل للتحليل. "
            + _query_details(ffmpeg, ffmpeg, result=filter_result)
        )

    missing_encoders = sorted(REQUIRED_ENCODERS - encoders)
    missing_filters = sorted(REQUIRED_FILTERS - filters)
    problems = []
    if missing_encoders:
        problems.append("الترميزات المطلوبة غير متوفرة: " + ", ".join(missing_encoders))
    if missing_filters:
        problems.append("الفلاتر المطلوبة غير متوفرة: " + ", ".join(missing_filters))
    if problems:
        diagnostic_result = filter_result if missing_filters else encoder_result
        raise RuntimeError(
            "نسخة FFmpeg الحالية لا تدعم متطلبات JAMRIG: " + "; ".join(problems)
            + ". ثبّت إصدار FFmpeg كاملًا يتضمن libx264 وAAC وlibass، وأضف مجلد bin إلى PATH. "
            + _query_details(ffmpeg, ffmpeg, result=diagnostic_result)
        )
