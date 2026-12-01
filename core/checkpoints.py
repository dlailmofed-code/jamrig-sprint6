from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


FINGERPRINT_SAMPLE_BYTES = 1024 * 1024


def fingerprint_file(path: str | Path, *, sample_bytes: int = FINGERPRINT_SAMPLE_BYTES) -> str:
    """Fingerprint a file using metadata and start/middle/end samples.

    This is a change detector, not a full-content cryptographic proof. It avoids
    reading all bytes of multi-GB videos while detecting common replacements.
    """
    target = Path(path).expanduser().resolve()
    digest = hashlib.sha256()
    digest.update(str(target).encode("utf-8"))
    digest.update(b"\0")
    if not target.is_file():
        digest.update(b"MISSING")
        return digest.hexdigest()
    stat = target.stat()
    digest.update(str(stat.st_size).encode("ascii"))
    digest.update(b"\0")
    digest.update(str(stat.st_mtime_ns).encode("ascii"))
    digest.update(b"\0")
    size = stat.st_size
    offsets = sorted({0, max(0, (size - sample_bytes) // 2), max(0, size - sample_bytes)})
    with target.open("rb") as stream:
        for offset in offsets:
            stream.seek(offset)
            sample = stream.read(sample_bytes)
            digest.update(str(offset).encode("ascii"))
            digest.update(b":")
            digest.update(hashlib.sha256(sample).digest())
            digest.update(b"\0")
    return digest.hexdigest()


@dataclass(frozen=True)
class Checkpoint:
    stage: str
    input_hash: str
    settings_hash: str
    model: str
    outputs: list[str]
    completed_at: str
    status: str = "completed"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CheckpointStore:
    """Atomic, stage-scoped checkpoint records; never removes user data."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    @staticmethod
    def hash_inputs(paths: Iterable[str | Path]) -> str:
        digest = hashlib.sha256()
        normalized = sorted((Path(path) for path in paths), key=lambda p: str(p))
        for path in normalized:
            digest.update(fingerprint_file(path).encode("ascii"))
            digest.update(b"\0")
        return digest.hexdigest()

    @staticmethod
    def hash_settings(settings: Any) -> str:
        payload = json.dumps(settings, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def path_for(self, stage: str) -> Path:
        if not stage or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for char in stage):
            raise ValueError("stage must contain only letters, digits, '_' or '-'")
        return self.directory / f"{stage}.json"

    def save(
        self,
        stage: str,
        *,
        inputs: Iterable[str | Path],
        settings: Any,
        outputs: Iterable[str | Path],
        model: str = "",
        status: str = "completed",
    ) -> Checkpoint:
        checkpoint = Checkpoint(
            stage=stage,
            input_hash=self.hash_inputs(inputs),
            settings_hash=self.hash_settings(settings),
            model=model,
            outputs=[str(Path(item)) for item in outputs],
            completed_at=datetime.now(timezone.utc).isoformat(),
            status=status,
        )
        target = self.path_for(stage)
        self.directory.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(prefix=f".{stage}.", suffix=".tmp", dir=target.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(checkpoint.to_dict(), stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, target)
        finally:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
        return checkpoint

    def load(self, stage: str) -> Checkpoint | None:
        try:
            payload = json.loads(self.path_for(stage).read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or payload.get("stage") != stage:
                return None
            return Checkpoint(
                stage=stage,
                input_hash=str(payload["input_hash"]),
                settings_hash=str(payload["settings_hash"]),
                model=str(payload.get("model", "")),
                outputs=[str(item) for item in payload.get("outputs", [])],
                completed_at=str(payload["completed_at"]),
                status=str(payload.get("status", "completed")),
            )
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            return None

    def is_reusable(self, stage: str, *, inputs: Iterable[str | Path], settings: Any, model: str = "") -> bool:
        checkpoint = self.load(stage)
        if checkpoint is None or checkpoint.status != "completed" or checkpoint.model != model:
            return False
        if checkpoint.input_hash != self.hash_inputs(inputs) or checkpoint.settings_hash != self.hash_settings(settings):
            return False
        return all(Path(output).is_file() for output in checkpoint.outputs)


def atomic_write_json(path: str | Path, payload: Any) -> None:
    """Write JSON through a visible .partial file and atomic replacement."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    try:
        with partial.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(partial, target)
    finally:
        try:
            partial.unlink()
        except FileNotFoundError:
            pass
