from __future__ import annotations

import ctypes
import json
import os
import tempfile
import uuid
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


JOBS_FOLDER_NAME = "JAMRIG Jobs"
JOB_SUBDIRECTORIES = ("artifacts", "logs", "temp")
RUNNING_MARKER = ".running"


def _windows_desktop() -> Path | None:
    """Return Windows Desktop known folder, including OneDrive redirection."""
    if os.name != "nt":
        return None
    try:
        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", ctypes.c_ulong),
                ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        desktop_guid = uuid.UUID("B4BFCC3A-DB2C-424C-B029-7FE99A87C641")
        data = desktop_guid.bytes_le
        folder_id = GUID(
            int.from_bytes(data[0:4], "little"),
            int.from_bytes(data[4:6], "little"),
            int.from_bytes(data[6:8], "little"),
            (ctypes.c_ubyte * 8).from_buffer_copy(data[8:]),
        )
        path = ctypes.c_wchar_p()
        shell32 = ctypes.windll.shell32
        shell32.SHGetKnownFolderPath.argtypes = [ctypes.POINTER(GUID), wintypes.DWORD, wintypes.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
        shell32.SHGetKnownFolderPath.restype = wintypes.LONG
        result = shell32.SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None, ctypes.byref(path))
        if result == 0 and path.value:
            resolved = Path(path.value)
            ctypes.windll.ole32.CoTaskMemFree(path)
            return resolved
    except (AttributeError, OSError, TypeError):
        return None
    return None


def _is_writable(directory: Path) -> bool:
    name: str | None = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".jamrig-write-test-", dir=directory)
        os.close(fd)
        Path(name).unlink()
        return True
    except OSError:
        if name:
            try:
                Path(name).unlink()
            except OSError:
                pass
        return False


def default_jobs_root(*, app_data: str | Path | None = None) -> Path:
    """Resolve configurable jobs root with Windows-safe Desktop fallbacks."""
    configured = os.environ.get("JAMRIG_JOBS_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    desktop = _windows_desktop()
    if desktop is None:
        desktop = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
    candidate = desktop / JOBS_FOLDER_NAME
    if _is_writable(candidate):
        return candidate
    fallback_base = Path(app_data or os.environ.get("APPDATA") or Path.home() / ".jamrig")
    fallback = fallback_base / JOBS_FOLDER_NAME
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


class JobStore:
    """Durable per-job workspace and metadata store."""

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root).expanduser().resolve() if root else default_jobs_root()

    def create(self, *, input_path: str | Path, config: dict[str, Any], job_id: str | None = None) -> Path:
        identifier = job_id or f"{datetime.now(timezone.utc):%Y%m%dT%H%M%S}_{uuid.uuid4().hex[:8]}"
        job_dir = self.root / identifier
        job_dir.mkdir(parents=True, exist_ok=False)
        for name in JOB_SUBDIRECTORIES:
            (job_dir / name).mkdir()
        self.write_metadata(job_dir, {
            "schema_version": 1,
            "job_id": identifier,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "input_path": str(Path(input_path).expanduser().resolve()),
            "config": config,
            "status": "created",
        })
        return job_dir

    def list_jobs(self) -> list[Path]:
        if not self.root.is_dir():
            return []
        jobs = []
        for path in self.root.iterdir():
            if path.is_dir() and self.metadata_path(path).is_file():
                jobs.append(path)
        return sorted(jobs, key=lambda path: path.stat().st_mtime_ns, reverse=True)

    @staticmethod
    def is_running(job_dir: str | Path) -> bool:
        return (Path(job_dir) / RUNNING_MARKER).is_file()

    @staticmethod
    def set_running(job_dir: str | Path, running: bool) -> None:
        marker = Path(job_dir) / RUNNING_MARKER
        if running:
            marker.write_text("running\n", encoding="utf-8")
        else:
            marker.unlink(missing_ok=True)

    @classmethod
    def mark_cancelled(cls, job_dir: str | Path, reason: str = "Cancelled by user") -> None:
        """Persist a resumable cancellation state and clear the running marker."""
        metadata = cls.read_metadata(job_dir)
        metadata["status"] = "cancelled"
        metadata["last_error"] = reason
        cls.write_metadata(job_dir, metadata)
        cls.set_running(job_dir, False)

    @staticmethod
    def reclaimable_size(job_dir: str | Path) -> int:
        root = Path(job_dir).resolve()
        if not root.is_dir():
            return 0
        total = 0
        for path in root.rglob("*"):
            if path.is_file() and not path.is_symlink():
                try:
                    total += path.stat().st_size
                except OSError:
                    pass
        return total

    def cleanup(self, job_dir: str | Path) -> int:
        target = Path(job_dir).resolve()
        root = self.root.resolve()
        if target.parent != root or not target.is_dir():
            raise ValueError("Only a direct child job workspace may be cleaned")
        if self.is_running(target):
            raise RuntimeError("Cannot clean a running JAMRIG job")
        reclaimable = self.reclaimable_size(target)
        import shutil
        shutil.rmtree(target)
        return reclaimable

    @staticmethod
    def metadata_path(job_dir: str | Path) -> Path:
        return Path(job_dir) / "job.json"

    @classmethod
    def read_metadata(cls, job_dir: str | Path) -> dict[str, Any]:
        payload = json.loads(cls.metadata_path(job_dir).read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise ValueError("Unsupported or invalid JAMRIG job metadata")
        return payload

    @classmethod
    def write_metadata(cls, job_dir: str | Path, payload: dict[str, Any]) -> None:
        target = cls.metadata_path(job_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".partial")
        updated = dict(payload)
        updated["updated_at"] = datetime.now(timezone.utc).isoformat()
        with partial.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(updated, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(partial, target)
