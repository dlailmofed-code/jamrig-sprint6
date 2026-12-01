from pathlib import Path

from tools.check_frozen_bundle import missing_config_files


def test_bundle_check_reports_missing_config_files(tmp_path: Path):
    source = tmp_path / "source" / "configs"
    source.mkdir(parents=True)
    (source / "platforms.json").write_text("{}", encoding="utf-8")
    (source / "style.example.json").write_text("{}", encoding="utf-8")
    internal_configs = tmp_path / "dist" / "jamrig" / "_internal" / "configs"
    internal_configs.mkdir(parents=True)
    (internal_configs / "platforms.json").write_text("{}", encoding="utf-8")

    assert missing_config_files(tmp_path / "dist" / "jamrig", source) == [Path("style.example.json")]


def test_bundle_check_passes_when_every_config_file_is_present(tmp_path: Path):
    source = tmp_path / "source" / "configs"
    source.mkdir(parents=True)
    nested = source / "nested"
    nested.mkdir()
    (source / "platforms.json").write_text("{}", encoding="utf-8")
    (nested / "example.env").write_text("KEY=value", encoding="utf-8")
    internal_configs = tmp_path / "dist" / "jamrig" / "_internal" / "configs"
    (internal_configs / "nested").mkdir(parents=True)
    (internal_configs / "platforms.json").write_text("{}", encoding="utf-8")
    (internal_configs / "nested" / "example.env").write_text("KEY=value", encoding="utf-8")

    assert missing_config_files(tmp_path / "dist" / "jamrig", source) == []
