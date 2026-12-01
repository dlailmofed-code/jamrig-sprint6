import json
import sys
from types import SimpleNamespace

from engine import transcribe as transcribe_module
from engine.transcribe import _transcribe_chunked, transcribe_to_srt


def test_transcription_falls_back_to_cpu_and_records_runtime(tmp_path, monkeypatch):
    calls = []
    transcription_options = []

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
        language_probability = 0.96
        duration = 0.5

    class FakeWhisperModel:
        def __init__(self, model_name, device, compute_type):
            calls.append((model_name, device, compute_type))
            if device == "cuda":
                raise RuntimeError("CUDA libraries unavailable")

        def transcribe(self, *args, **kwargs):
            transcription_options.append(kwargs)
            return iter([Segment()]), Info()

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=FakeWhisperModel))
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"fixture")
    srt_path, transcript_path = transcribe_to_srt(media, tmp_path / "out", language="auto")

    data = json.loads(transcript_path.read_text(encoding="utf-8"))
    assert calls == [
        ("large-v3-turbo", "cuda", "int8_float16"),
        ("large-v3-turbo", "cpu", "int8"),
    ]
    assert data["device"] == "cpu"
    assert data["language"] == "ar"
    assert data["language_probability"] == 0.96
    assert transcription_options[0]["language"] is None
    assert srt_path.name == "clip.captions.srt"
    assert "CUDA libraries unavailable" in data["fallback_reason"]
    assert data["segments"][0]["text"] == "مرحبا"


def test_transcription_reports_segment_end_against_audio_duration(tmp_path, monkeypatch):
    progress = []

    class Segment:
        start = 1.0
        end = 2.5
        text = " hello "
        words = []

    class Info:
        language = "en"
        language_probability = 1.0
        duration = 5.0

    class FakeWhisperModel:
        def __init__(self, *_args, **_kwargs):
            pass

        def transcribe(self, *_args, **_kwargs):
            return iter([Segment()]), Info()

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=FakeWhisperModel))
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"fixture")
    transcribe_to_srt(
        media, tmp_path / "out", language="auto",
        progress_callback=lambda *item: progress.append(item),
    )

    assert progress == [(2.5, 5.0, "2.5 / 5.0 audio seconds")]


def test_chunked_transcription_resumes_after_generator_crash(tmp_path, monkeypatch):
    source = tmp_path / "long.mp4"
    source.write_bytes(b"fixture")
    checkpoint = tmp_path / "transcription.json"
    monkeypatch.setattr(transcribe_module, "_probe_audio_duration", lambda _path: 1205.0)

    class Segment:
        def __init__(self, start, end, text):
            self.start, self.end, self.text, self.words = start, end, text, []

    class FakeModel:
        def __init__(self, crash_once=False):
            self.calls = []
            self.crash_once = crash_once

        def transcribe(self, _path, **kwargs):
            window = tuple(kwargs["clip_timestamps"])
            self.calls.append(window)
            index = int(window[0] // 600)

            def generate():
                yield Segment(window[0] + 2, window[0] + 3, f"chunk {index}")
                if self.crash_once and index == 1:
                    raise RuntimeError("simulated crash")

            return generate(), SimpleNamespace(duration=window[1] - window[0], language="en")

    first = FakeModel(crash_once=True)
    try:
        _transcribe_chunked(first, source, checkpoint, "en", chunk_seconds=600, overlap_seconds=1,
                            model_name="test", progress_callback=None)
    except RuntimeError as exc:
        assert str(exc) == "simulated crash"
    else:
        raise AssertionError("the fake transcriber should crash during chunk 1")
    assert first.calls == [(0, 600), (600, 1200)]
    saved = json.loads(checkpoint.read_text(encoding="utf-8"))
    assert [chunk["index"] for chunk in saved["chunks"]] == [0]

    second = FakeModel()
    rows, info = _transcribe_chunked(second, source, checkpoint, "en", chunk_seconds=600, overlap_seconds=1,
                                     model_name="test", progress_callback=None)
    assert second.calls == [(600, 1200), (1200, 1205.0)]
    assert [row["text"] for row in rows] == ["chunk 0", "chunk 1", "chunk 2"]
    assert info.duration == 1205.0
