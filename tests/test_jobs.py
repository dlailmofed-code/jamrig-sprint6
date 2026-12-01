from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from core.checkpoints import CheckpointStore, fingerprint_file
from core.jobs import JobStore, default_jobs_root


def test_fingerprint_samples_metadata_without_full_file_hash(tmp_path):
    source = tmp_path / "large.bin"
    sample = 1024 * 1024
    source.write_bytes(b"a" * (5 * sample))
    original_stat = source.stat()
    first = fingerprint_file(source, sample_bytes=sample)
    middle = bytearray(b"a" * (5 * sample))
    middle[sample + 123:sample + 137] = b"CHANGED-MIDDLE"
    source.write_bytes(middle)
    os.utime(source, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
    assert fingerprint_file(source, sample_bytes=sample) == first
    source.write_bytes(b"CHANGED-START" + b"a" * (5 * sample - 13))
    assert fingerprint_file(source, sample_bytes=sample) != first


def test_checkpoint_input_hash_uses_sampled_fingerprint(tmp_path):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"source")
    store = CheckpointStore(tmp_path / "checkpoints")
    output = tmp_path / "out.json"
    output.write_text("{}", encoding="utf-8")
    store.save("transcribe", inputs=[source], settings={}, outputs=[output])
    assert store.is_reusable("transcribe", inputs=[source], settings={})


def test_job_store_creates_expected_layout_and_atomic_metadata(tmp_path):
    input_path = tmp_path / "input.mp4"
    input_path.write_bytes(b"input")
    job = JobStore(tmp_path / "JAMRIG Jobs").create(
        input_path=input_path, config={"language": "auto"}, job_id="job-1"
    )
    assert sorted(path.name for path in job.iterdir()) == ["artifacts", "job.json", "logs", "temp"]
    metadata = json.loads((job / "job.json").read_text(encoding="utf-8"))
    assert metadata["input_path"] == str(input_path.resolve())
    assert not (job / "job.json.partial").exists()


def test_configured_jobs_root_wins(tmp_path, monkeypatch):
    configured = tmp_path / "configured"
    monkeypatch.setenv("JAMRIG_JOBS_ROOT", str(configured))
    assert default_jobs_root() == configured.resolve()


def test_cleanup_reports_size_and_protects_running_job_and_original(tmp_path):
    source = tmp_path / "original.mp4"
    source.write_bytes(b"ORIGINAL")
    store = JobStore(tmp_path / "jobs")
    job = store.create(input_path=source, config={}, job_id="job-1")
    artifact = job / "artifacts" / "partial.bin"
    artifact.write_bytes(b"artifact-data")
    assert store.reclaimable_size(job) >= len(b"artifact-data")
    store.set_running(job, True)
    with pytest.raises(RuntimeError):
        store.cleanup(job)
    assert source.read_bytes() == b"ORIGINAL"
    store.set_running(job, False)
    reclaimed = store.cleanup(job)
    assert reclaimed >= len(b"artifact-data")
    assert not job.exists()
    assert source.exists()


def test_cleanup_rejects_outside_workspace(tmp_path):
    store = JobStore(tmp_path / "jobs")
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(ValueError):
        store.cleanup(outside)


def test_cancelled_job_state_is_resumable_and_clears_running_marker(tmp_path):
    store = JobStore(tmp_path / "jobs")
    job = store.create(input_path=tmp_path / "source.mp4", config={"output_dir": str(tmp_path / "out")})
    JobStore.set_running(job, True)

    JobStore.mark_cancelled(job, "CancellationRequested")
    metadata = JobStore.read_metadata(job)

    assert metadata["status"] == "cancelled"
    assert metadata["last_error"] == "CancellationRequested"
    assert not JobStore.is_running(job)
    assert metadata["input_path"].endswith("source.mp4")
    assert metadata["config"]["output_dir"].endswith("out")
