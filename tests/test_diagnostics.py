from types import SimpleNamespace

import pytest

from engine import diagnostics


VIDEO_FILTERS = {
    "boxblur", "concat", "crop", "format", "overlay", "pad", "scale",
    "split", "subtitles", "trim",
}


def sample_filter_listing(names=None, *, newline="\n"):
    names = sorted(diagnostics.REQUIRED_FILTERS if names is None else names)
    lines = [
        "Filters:",
        "  T.. = Timeline support",
        "  .S. = Slice threading",
        "  ..C = Command support",
        "  A = Audio input/output",
        "  V = Video input/output",
        "  N = Dynamic number and/or type of input/output",
        "  | = Source or sink filter",
    ]
    flags = ["...", "T.C", ".S.", "TS."]
    for index, name in enumerate(names):
        direction = "V->V" if name in VIDEO_FILTERS else "A->A"
        lines.append(f" {flags[index % len(flags)]} {name} {direction} sample filter")
    return newline.join(lines) + newline


def run_preflight_with_filters(monkeypatch, filter_output, *, encoder_output=None):
    if encoder_output is None:
        encoder_output = b" V....D libx264 H.264 encoder\r\n A....D aac AAC encoder\r\n"

    def fake_run(command, **kwargs):
        assert kwargs == {"capture_output": True, "timeout": 15, "check": False}
        if command[-1] == "-encoders":
            return SimpleNamespace(stdout=encoder_output, stderr=b"", returncode=0)
        if command[-1] == "-filters":
            return SimpleNamespace(stdout=filter_output, stderr=b"", returncode=0)
        return SimpleNamespace(stdout=b"ffprobe version test\r\n", stderr=b"", returncode=0)

    monkeypatch.setattr(diagnostics.shutil, "which", lambda name: f"C:\\JAMRIG\\ffmpeg\\bin\\{name}.exe")
    monkeypatch.setattr(diagnostics.subprocess, "run", fake_run)


def test_ffmpeg_preflight_accepts_gyan_style_windows_crlf_filter_listing(monkeypatch):
    output = sample_filter_listing(newline="\r\n").encode("utf-8")
    run_preflight_with_filters(monkeypatch, output)

    diagnostics.ffmpeg_preflight()


def test_ffmpeg_preflight_handles_non_utf8_filter_description_bytes(monkeypatch):
    output = sample_filter_listing(newline="\r\n").encode("utf-8") + b"\xff\r\n"
    run_preflight_with_filters(monkeypatch, output)

    diagnostics.ffmpeg_preflight()


def test_ffmpeg_preflight_rejects_empty_filter_output_as_query_failure(monkeypatch):
    run_preflight_with_filters(monkeypatch, b"")

    with pytest.raises(RuntimeError, match="تعذر الاستعلام عن FFmpeg") as error:
        diagnostics.ffmpeg_preflight()

    message = str(error.value)
    assert "الفلاتر المطلوبة غير متوفرة" not in message
    assert "مسار FFmpeg المستخدم: C:\\JAMRIG\\ffmpeg\\bin\\ffmpeg.exe" in message
    assert "رمز الخروج: 0" in message
    assert "بداية الخرج (أول 200 محرف): (فارغ)" in message


@pytest.mark.parametrize("output", [b"not a filter listing\r\n", b"Filters:\r\nlegend only\r\n"])
def test_ffmpeg_preflight_rejects_unparseable_filter_output_as_query_failure(monkeypatch, output):
    run_preflight_with_filters(monkeypatch, output)

    with pytest.raises(RuntimeError, match="تعذر الاستعلام عن FFmpeg"):
        diagnostics.ffmpeg_preflight()


def test_ffmpeg_preflight_reports_only_a_truly_missing_filter_with_query_details(monkeypatch):
    available = diagnostics.REQUIRED_FILTERS - {"scale"}
    output = sample_filter_listing(available, newline="\r\n").encode("utf-8")
    run_preflight_with_filters(monkeypatch, output)

    with pytest.raises(RuntimeError, match="scale") as error:
        diagnostics.ffmpeg_preflight()

    message = str(error.value)
    assert "الفلاتر المطلوبة غير متوفرة: scale" in message
    assert "مسار FFmpeg المستخدم: C:\\JAMRIG\\ffmpeg\\bin\\ffmpeg.exe" in message
    assert "رمز الخروج: 0" in message
    assert "بداية الخرج (أول 200 محرف):" in message
    assert "Filters:" in message


def test_ffmpeg_preflight_reports_missing_encoder_with_actionable_arabic(monkeypatch):
    run_preflight_with_filters(
        monkeypatch,
        sample_filter_listing(newline="\r\n").encode("utf-8"),
        encoder_output=b" A....D aac AAC encoder\r\n",
    )

    with pytest.raises(RuntimeError, match="libx264") as error:
        diagnostics.ffmpeg_preflight()
    assert "ثبّت" in str(error.value)
    assert "مسار FFmpeg المستخدم:" in str(error.value)
    assert "رمز الخروج: 0" in str(error.value)


def test_ffmpeg_preflight_reports_missing_binary_in_arabic(monkeypatch):
    monkeypatch.setattr(diagnostics.shutil, "which", lambda name: None if name == "ffprobe" else "/tools/ffmpeg")
    with pytest.raises(RuntimeError, match="ffprobe"):
        diagnostics.ffmpeg_preflight()
