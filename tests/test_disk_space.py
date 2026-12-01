from types import SimpleNamespace

import pytest

from core import disk_space
from core.disk_space import InsufficientDiskSpaceError, preflight_output_volume


def test_preflight_uses_actual_nearest_existing_output_volume(tmp_path, monkeypatch):
    source = tmp_path / "input.mp4"
    source.write_bytes(b"x" * 100)
    output = tmp_path / "not-created" / "nested"
    monkeypatch.setattr(disk_space.shutil, "disk_usage", lambda path: SimpleNamespace(free=10_000, total=20_000, used=10_000))
    result = preflight_output_volume(source, output, reserve_bytes=100)
    assert result.volume_path == tmp_path.resolve()
    assert result.ok
    assert result.input_bytes == 100
    assert result.required_bytes == 300


def test_preflight_reports_clear_error_before_processing(tmp_path, monkeypatch):
    source = tmp_path / "input.mp4"
    source.write_bytes(b"x" * 100)
    monkeypatch.setattr(disk_space.shutil, "disk_usage", lambda _path: SimpleNamespace(free=50, total=100, used=50))
    with pytest.raises(InsufficientDiskSpaceError, match="free=50.0 B") as error:
        preflight_output_volume(source, tmp_path / "out", reserve_bytes=100)
    assert "estimated_required=300.0 B" in str(error.value)
    assert str(tmp_path) in str(error.value)
