import json
from pathlib import Path

import pytest

from engine.media import MediaInfo
import engine.pipeline as pipeline


def test_pipeline_censors_edited_outputs_but_preserves_full_original(tmp_path, monkeypatch):
    source = tmp_path / "raw.mp4"
    source.write_bytes(b"unchanged-source")
    info = MediaInfo(
        path=str(source), duration_seconds=2.0, width=640, height=360,
        fps=30.0, video_codec="h264", audio_codec="aac",
        format_name="mp4", size_bytes=source.stat().st_size,
    )
    monkeypatch.setattr(pipeline, "probe_media", lambda _path: info)

    def write_manifest(_info, output_dir, _resolution, _platforms):
        path = Path(output_dir) / "processing_manifest.json"
        path.write_text("{}", encoding="utf-8")
        return path

    monkeypatch.setattr(pipeline, "write_manifest", write_manifest)
    transcript_rows = [{
        "start": 0.5,
        "end": 0.9,
        "text": "fuck",
        "words": [{"start": 0.55, "end": 0.8, "word": " fuck"}],
    }]

    def transcribe(_source, output_dir, *_args, **_kwargs):
        transcript_path = Path(output_dir) / "raw.transcript.json"
        transcript_path.write_text(json.dumps({"language": "en", "segments": transcript_rows}), encoding="utf-8")
        srt_path = Path(output_dir) / "raw.captions.srt"
        srt_path.write_text("", encoding="utf-8")
        return srt_path, transcript_path

    monkeypatch.setattr(pipeline, "transcribe_to_srt", transcribe)
    censor_calls = []

    def censor_render(input_path, output_path, ranges, duration, sound):
        censor_calls.append((Path(input_path), ranges, duration, sound))
        Path(output_path).write_bytes(b"censored-audio-video")
        return Path(output_path)

    monkeypatch.setattr(pipeline, "render_censored_source", censor_render)

    def render(_input, output, *_args, **_kwargs):
        target = Path(output)
        target.write_bytes(b"rendered")
        return target

    monkeypatch.setattr(pipeline, "detect_silences", lambda _path: [])
    monkeypatch.setattr(pipeline, "render_without_silence", render)
    monkeypatch.setattr(pipeline, "render_platform", render)
    monkeypatch.setattr(pipeline, "check_outputs", lambda *_args, **_kwargs: {"ok": True})

    report = pipeline.process_video(
        str(source), str(tmp_path / "out"), ["youtube"],
        censor_sound="duck", censor_words=["fuck"],
    )

    assert len(censor_calls) == 1
    assert censor_calls[0][0] == source
    assert censor_calls[0][1][0] == pytest.approx((0.5, 0.85))
    assert censor_calls[0][2:] == (2.0, "duck")
    assert Path(report["outputs"]["full_original"]).read_bytes() == b"unchanged-source"
    assert report["audio_censor"]["sound"] == "duck"
    assert report["audio_censor"]["censored_spans"] == 1
    assert any("audio_censor_review" in warning for warning in report["warnings"])
