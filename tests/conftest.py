from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def mock_system_ffmpeg_preflight_for_pipeline_tests(request, monkeypatch):
    """Keep pipeline behavior tests independent of the host FFmpeg installation.

    Capability checks are tested directly in test_diagnostics.py. Pipeline smoke
    tests still execute real FFmpeg commands where available; only this separate
    host-capability gate is replaced.
    """
    if request.node.path.name.startswith("test_pipeline_"):
        from engine import pipeline

        monkeypatch.setattr(pipeline, "ffmpeg_preflight", lambda: None)
