from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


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
            digest.update(str(path.name).encode("utf-8"))
            digest.update(b"\0")
            if not path.is_file():
                digest.update(b"MISSING")
                continue
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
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
