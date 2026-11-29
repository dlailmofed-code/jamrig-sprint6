import json
import sys
from types import SimpleNamespace

from engine.transcribe import transcribe_to_srt


def test_transcription_falls_back_to_cpu_and_records_runtime(tmp_path, monkeypatch):
    calls = []

    class Word:
        start = 0.1
        end = 0.3
        word = "مرحبا"

    class Segment:
        start = 0.0
        end = 0.5
        text = " مرحبا "
        words = [Word()]

    class Info:
        language = "ar"
        duration = 0.5

    class FakeWhisperModel:
        def __init__(self, model_name, device, compute_type):
            calls.append((model_name, device, compute_type))
            if device == "cuda":
                raise RuntimeError("CUDA libraries unavailable")

        def transcribe(self, *args, **kwargs):
            return iter([Segment()]), Info()

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=FakeWhisperModel))
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"fixture")
    _srt, transcript_path = transcribe_to_srt(media, tmp_path / "out")

    data = json.loads(transcript_path.read_text(encoding="utf-8"))
    assert calls == [
        ("large-v3-turbo", "cuda", "int8_float16"),
        ("large-v3-turbo", "cpu", "int8"),
    ]
    assert data["device"] == "cpu"
    assert "CUDA libraries unavailable" in data["fallback_reason"]
    assert data["segments"][0]["text"] == "مرحبا"
