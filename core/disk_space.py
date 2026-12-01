from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path


SAFETY_RESERVE_BYTES = 512 * 1024 * 1024


@dataclass(frozen=True)
class DiskPreflight:
    volume_path: Path
    free_bytes: int
    required_bytes: int
    input_bytes: int

    @property
    def ok(self) -> bool:
        return self.free_bytes >= self.required_bytes

    def message(self) -> str:
        state = "sufficient" if self.ok else "insufficient"
        return (
            f"Disk space {state} on {self.volume_path}: "
            f"free={format_bytes(self.free_bytes)}, "
            f"estimated_required={format_bytes(self.required_bytes)}, "
            f"input={format_bytes(self.input_bytes)}"
        )


class InsufficientDiskSpaceError(RuntimeError):
    def __init__(self, result: DiskPreflight):
        self.result = result
        super().__init__(result.message())


def format_bytes(value: int) -> str:
    amount = float(max(0, value))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{value} B"


def _nearest_existing(path: Path) -> Path:
    candidate = path.expanduser().resolve()
    while not candidate.exists() and candidate != candidate.parent:
        candidate = candidate.parent
    return candidate


def estimate_required_bytes(input_path: str | Path, *, reserve_bytes: int = SAFETY_RESERVE_BYTES) -> int:
    size = Path(input_path).expanduser().stat().st_size
    # Source plus a rendered working copy and sidecars; keep a conservative reserve.
    return size * 2 + reserve_bytes


def preflight_output_volume(
    input_path: str | Path,
    output_path: str | Path,
    *,
    reserve_bytes: int = SAFETY_RESERVE_BYTES,
) -> DiskPreflight:
    source = Path(input_path).expanduser().resolve()
    output = _nearest_existing(Path(output_path))
    usage = shutil.disk_usage(output)
    result = DiskPreflight(
        volume_path=output,
        free_bytes=int(usage.free),
        required_bytes=estimate_required_bytes(source, reserve_bytes=reserve_bytes),
        input_bytes=source.stat().st_size,
    )
    if not result.ok:
        raise InsufficientDiskSpaceError(result)
    return result
