from pathlib import Path
from types import SimpleNamespace

import pytest

from engine import pipeline


def test_transcription_on_video_without_audio_has_clear_arabic_message(monkeypatch, tmp_path):
    source = tmp_path / "video.mp4"
    source.write_bytes(b"video")
    monkeypatch.setattr(pipeline, "ffmpeg_preflight", lambda: None)
    monkeypatch.setattr(pipeline, "probe_media", lambda _path: SimpleNamespace(
        audio_codec=None, audio_stream_count=0,
    ))

    with pytest.raises(ValueError, match="لا يحتوي ملف الفيديو على مسار صوتي"):
        pipeline.process_video(
            str(source), str(tmp_path / "out"), ["youtube"], transcribe=True,
        )
