from __future__ import annotations

import json
import sys
from types import ModuleType

import pytest

from core.checkpoints import CheckpointStore
from core.errors import JamrigError, error_info
from engine.repair import RepairManager, RepairReport


def test_checkpoint_is_atomic_and_reusable_only_for_matching_inputs(tmp_path):
    source = tmp_path / "source.bin"
    output = tmp_path / "transcript.json"
    source.write_bytes(b"input")
    output.write_text("{}", encoding="utf-8")
    store = CheckpointStore(tmp_path / "checkpoints")

    saved = store.save("transcribe", inputs=[source], settings={"lang": "ar"}, outputs=[output], model="whisper")

    assert store.load("transcribe") == saved
    assert store.is_reusable("transcribe", inputs=[source], settings={"lang": "ar"}, model="whisper")
    assert not store.is_reusable("transcribe", inputs=[source], settings={"lang": "en"}, model="whisper")
    source.write_bytes(b"changed")
    assert not store.is_reusable("transcribe", inputs=[source], settings={"lang": "ar"}, model="whisper")
    assert list((tmp_path / "checkpoints").glob("*.tmp")) == []


def test_checkpoint_rejects_unsafe_stage(tmp_path):
    store = CheckpointStore(tmp_path)
    with pytest.raises(ValueError):
        store.path_for("../outside")


def test_error_metadata_is_stable_and_legacy_errors_are_wrapped():
    error = JamrigError("disk unavailable", code="DISK_FULL", stage="download", retryable=True)
    assert error_info(error).code == "DISK_FULL"
    assert error.info.retryable is True
    assert error_info(ValueError("bad"), stage="probe").stage == "probe"


def test_repair_manager_does_not_claim_unconfigured_repairs_or_mutate_files():
    manager = RepairManager()
    with pytest.raises(ValueError, match="No safe repair"):
        manager.repair("whisper")


def test_repair_manager_uses_explicit_injected_action():
    manager = RepairManager(actions={"whisper": lambda: RepairReport("whisper", "verified", "ok", [])})
    assert manager.repair_whisper().status == "verified"


def test_whisper_verify_mode_never_runs_repair_action(monkeypatch):
    from engine.repair import DiagnosticItem, DiagnosticReport

    called = []
    manager = RepairManager(actions={"whisper": lambda: called.append("repair") or RepairReport("whisper", "fixed", "", [])})
    monkeypatch.setattr(manager, "diagnose", lambda: DiagnosticReport([DiagnosticItem("whisper", "missing", "missing")] ))
    assert manager.repair_whisper(mode="verify").status == "missing"
    assert called == []


def test_huggingface_progress_uses_non_null_stream_when_stderr_is_none(monkeypatch, tmp_path):
    from engine import first_run as setup

    class FakeTqdm:
        def __init__(self, *args, **kwargs):
            stream = kwargs.get("file")
            assert stream is not None
            assert callable(stream.write) and callable(stream.flush)
            self.desc = kwargs.get("desc", "")
            self.n = 0

        def update(self, amount=1):
            self.n += amount

    hub = ModuleType("huggingface_hub")

    def snapshot_download(**kwargs):
        progress_type = kwargs["tqdm_class"]
        progress_type(total=5, desc="model.bin").update(5)
        progress_type(total=1, desc="other", file=None).update(1)
        return str(tmp_path)

    hub.snapshot_download = snapshot_download
    utils = ModuleType("huggingface_hub.utils")
    utils.tqdm = FakeTqdm
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setitem(sys.modules, "huggingface_hub.utils", utils)
    monkeypatch.setattr(setup.sys, "stderr", None)

    result = setup._snapshot_download(tmp_path, report=lambda *_event: None, file_sizes={"model.bin": 5})
    assert result == tmp_path
