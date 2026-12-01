from types import SimpleNamespace

import pytest

from engine import diagnostics


def test_ffmpeg_preflight_accepts_required_capabilities(monkeypatch):
    output_enc = " V....D libx264 H.264 encoder\n A....D aac AAC encoder\n"
    output_filters = "".join(f" ... {name} description\n" for name in diagnostics.REQUIRED_FILTERS)

    def fake_run(command, **kwargs):
        if command[-1] == "-encoders":
            return SimpleNamespace(stdout=output_enc, stderr="")
        if command[-1] == "-filters":
            return SimpleNamespace(stdout=output_filters, stderr="")
        return SimpleNamespace(stdout="ffprobe version test", stderr="")

    monkeypatch.setattr(diagnostics.shutil, "which", lambda name: f"/tools/{name}")
    monkeypatch.setattr(diagnostics.subprocess, "run", fake_run)
    diagnostics.ffmpeg_preflight()


def test_ffmpeg_preflight_reports_missing_encoder_with_actionable_arabic(monkeypatch):
    monkeypatch.setattr(diagnostics.shutil, "which", lambda name: f"/tools/{name}")

    def fake_run(command, **kwargs):
        if command[-1] == "-encoders":
            return SimpleNamespace(stdout=" A....D aac AAC encoder\n", stderr="")
        if command[-1] == "-filters":
            return SimpleNamespace(stdout="".join(f" ... {name} filter\n" for name in diagnostics.REQUIRED_FILTERS), stderr="")
        return SimpleNamespace(stdout="ffprobe", stderr="")

    monkeypatch.setattr(diagnostics.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="libx264") as error:
        diagnostics.ffmpeg_preflight()
    assert "ثبّت" in str(error.value)


def test_ffmpeg_preflight_reports_missing_binary_in_arabic(monkeypatch):
    monkeypatch.setattr(diagnostics.shutil, "which", lambda name: None if name == "ffprobe" else "/tools/ffmpeg")
    with pytest.raises(RuntimeError, match="ffprobe"):
        diagnostics.ffmpeg_preflight()
