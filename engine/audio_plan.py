from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

AudioKind = Literal["voice", "game", "music", "sfx", "noise", "unknown", "dub"]
AUDIO_KINDS = {"voice", "game", "music", "sfx", "noise", "unknown", "dub"}


@dataclass
class AudioTrack:
    id: str
    kind: AudioKind
    gain_db: float = 0.0
    muted: bool = False
    source_stream_index: int | None = None
    duck_target: str | None = None


@dataclass
class DuckingPlan:
    enabled: bool = False
    attack_ms: int = 80
    release_ms: int = 350
    depth_db: float = -10.0


@dataclass
class AudioPlan:
    schema_version: int
    tracks: list[AudioTrack]
    ducking: DuckingPlan = field(default_factory=DuckingPlan)
    separation_confidence: float | None = None
    separation_status: str = "not_assessed"
    warnings: list[str] = field(default_factory=list)

    def validate(self) -> None:
        if self.schema_version != 1:
            raise ValueError("unsupported AudioPlan schema_version")
        ids = set()
        for track in self.tracks:
            if not track.id or track.id in ids:
                raise ValueError("audio track IDs must be unique non-empty strings")
            ids.add(track.id)
            if track.kind not in AUDIO_KINDS:
                raise ValueError(f"unsupported audio track kind: {track.kind}")
            if isinstance(track.gain_db, bool) or not isinstance(track.gain_db, (int, float)) or not math.isfinite(float(track.gain_db)) or not -60 <= float(track.gain_db) <= 12:
                raise ValueError("audio track gain_db must be finite and between -60 and 12")
            if not isinstance(track.muted, bool):
                raise ValueError("audio track muted must be a boolean")
            if track.source_stream_index is not None and (isinstance(track.source_stream_index, bool) or not isinstance(track.source_stream_index, int) or track.source_stream_index < 0):
                raise ValueError("source_stream_index must be a non-negative integer")
        if self.separation_confidence is not None and (
            isinstance(self.separation_confidence, bool)
            or not isinstance(self.separation_confidence, (int, float))
            or not math.isfinite(float(self.separation_confidence))
            or not 0 <= float(self.separation_confidence) <= 1
        ):
            raise ValueError("separation_confidence must be between 0 and 1")
        if self.separation_status not in {"not_assessed", "separate_streams", "mixed_source", "estimated"}:
            raise ValueError("separation_status is invalid")
        if not isinstance(self.ducking.enabled, bool):
            raise ValueError("ducking.enabled must be a boolean")
        if any(isinstance(value, bool) or not isinstance(value, int) for value in (self.ducking.attack_ms, self.ducking.release_ms)):
            raise ValueError("ducking attack/release must be integer milliseconds")
        if not 1 <= self.ducking.attack_ms <= 1000 or not 10 <= self.ducking.release_ms <= 5000:
            raise ValueError("ducking attack/release values are outside safe bounds")
        if isinstance(self.ducking.depth_db, bool) or not isinstance(self.ducking.depth_db, (int, float)) or not math.isfinite(float(self.ducking.depth_db)) or not -24 <= float(self.ducking.depth_db) <= 0:
            raise ValueError("ducking depth_db must be between -24 and 0")
        if not isinstance(self.warnings, list) or any(not isinstance(item, str) for item in self.warnings):
            raise ValueError("audio warnings must be strings")

    def to_dict(self) -> dict:
        self.validate()
        return asdict(self)


def build_audio_plan(audio_stream_count: int, *, dubbing_enabled: bool = False) -> AudioPlan:
    if isinstance(audio_stream_count, bool) or not isinstance(audio_stream_count, int) or audio_stream_count < 0:
        raise ValueError("audio_stream_count must be a non-negative integer")
    source_gain = -11.0 if dubbing_enabled else 0.0
    tracks = [
        AudioTrack(id=f"source_audio_{index}", kind="unknown", gain_db=source_gain, source_stream_index=index)
        for index in range(audio_stream_count)
    ]
    warnings = []
    if audio_stream_count == 1:
        status = "mixed_source"
        warnings.append("single_source_audio_track_unclassified: voice, game and music are not separated; manual balance review is recommended")
    elif audio_stream_count > 1:
        status = "separate_streams"
        warnings.append("multiple_audio_streams_detected: source stream count is recorded but roles are not inferred; the dubbed renderer currently uses the default audio stream only")
    else:
        status = "not_assessed"
        warnings.append("no_source_audio_stream_detected")
    if dubbing_enabled:
        tracks.append(AudioTrack(id="dub_voice", kind="dub", gain_db=-1.0, source_stream_index=None, duck_target="source_audio_0" if audio_stream_count else None))
        if audio_stream_count:
            warnings.append("dubbing_ducks_or_lowers_the_whole_source_mix; it does not isolate game audio from original speech")
        else:
            warnings.append("dubbing_has_no_source_audio_to_mix_with")
    plan = AudioPlan(
        schema_version=1,
        tracks=tracks,
        ducking=DuckingPlan(enabled=bool(dubbing_enabled and audio_stream_count), attack_ms=80, release_ms=350, depth_db=-10.0),
        separation_confidence=None,
        separation_status=status,
        warnings=warnings,
    )
    plan.validate()
    return plan


def write_audio_plan(plan: AudioPlan, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)
    return target


def gain_db_to_linear(gain_db: float) -> float:
    if isinstance(gain_db, bool) or not isinstance(gain_db, (int, float)) or not math.isfinite(float(gain_db)):
        raise ValueError("gain_db must be a finite number")
    return 10 ** (float(gain_db) / 20.0)
