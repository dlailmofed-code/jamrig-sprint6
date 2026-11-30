from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from engine.audio_plan import AudioPlan, AudioTrack, build_audio_plan, gain_db_to_linear, write_audio_plan
from engine.dubbing import render_dubbed_source


def test_single_mixed_track_is_not_mislabeled_as_voice_or_game():
    plan = build_audio_plan(1, dubbing_enabled=True)
    assert plan.separation_status == "mixed_source"
    assert plan.separation_confidence is None
    assert plan.tracks[0].kind == "unknown"
    assert any("not separated" in warning for warning in plan.warnings)
    assert any("whole_source_mix" in warning for warning in plan.warnings)
    assert plan.ducking.enabled is True
    assert plan.tracks[0].gain_db == -11.0


def test_multiple_streams_are_counted_without_claiming_semantic_classification():
    plan = build_audio_plan(2)
    assert plan.separation_status == "separate_streams"
    assert [track.source_stream_index for track in plan.tracks] == [0, 1]
    assert all(track.kind == "unknown" for track in plan.tracks)
    assert any("roles are not inferred" in warning for warning in plan.warnings)


def test_audio_plan_validation_gain_and_atomic_json(tmp_path):
    plan = build_audio_plan(1)
    path = write_audio_plan(plan, tmp_path / "audio_plan.json")
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 1
    assert gain_db_to_linear(-20) == pytest.approx(0.1)
    with pytest.raises(ValueError, match="gain_db"):
        AudioPlan(1, [AudioTrack("x", "voice", 20)]).validate()


def test_audio_and_caption_schema_files_are_valid_json_contracts():
    root = Path(__file__).resolve().parents[1] / "schemas"
    audio_schema = json.loads((root / "audio_plan.schema.json").read_text(encoding="utf-8"))
    caption_schema = json.loads((root / "caption.schema.json").read_text(encoding="utf-8"))
    assert "tracks" in audio_schema["required"]
    assert "review_status" in caption_schema["required"]


def test_dub_renderer_uses_configurable_gain_and_sidechain_compression(monkeypatch, tmp_path):
    source = tmp_path / "input.mp4"
    voice = tmp_path / "voice.wav"
    source.write_bytes(b"fixture")
    voice.write_bytes(b"not-a-wave; duration estimate falls back to cue range")
    observed = {}

    def fake_run(command, **kwargs):
        observed["command"] = command
        observed["kwargs"] = kwargs
        Path(command[-1]).write_bytes(b"rendered")
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr("engine.dubbing.shutil.which", lambda _name: "/usr/bin/ffmpeg")
    monkeypatch.setattr("engine.dubbing.subprocess.run", fake_run)
    plan = build_audio_plan(1, dubbing_enabled=True).to_dict()
    result = render_dubbed_source(source, tmp_path / "dubbed.mp4", [(voice, 1.0, 2.0)], 5.0, audio_plan=plan)
    command = observed["command"]
    graph = command[command.index("-filter_complex") + 1]
    assert result.is_file()
    assert "sidechaincompress=" in graph
    assert "attack=80:release=350" in graph
    assert "volume=0.281838" in graph
    assert "alimiter=limit=0.95" in graph
