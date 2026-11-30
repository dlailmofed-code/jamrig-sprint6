import hashlib
import json
import sys
from types import SimpleNamespace

import pytest

import engine.first_run as setup


def test_model_tags_are_compared_without_losing_explicit_tag():
    assert setup.canonical_model_name("DeepSeek-R1:8b") == "deepseek-r1:8b"
    assert setup.canonical_model_name("qwen2.5") == "qwen2.5:latest"
    installed = [{"name": "deepseek-r1:8b"}, {"model": "qwen2.5:latest"}]
    assert setup.missing_required_models(installed) == ["qwen3-vl:4b", "qwen2.5:3b"]


def test_disk_preflight_uses_registry_file_sizes_and_preserves_existing_models(tmp_path):
    model_dir = tmp_path / "ollama" / "models"
    blobs = model_dir / "blobs"
    blobs.mkdir(parents=True)
    existing_content = b"x" * 100
    existing_digest = hashlib.sha256(existing_content).hexdigest()
    (blobs / ("sha256-" + existing_digest)).write_bytes(existing_content)
    loaded = []

    def manifest(name):
        loaded.append(name)
        return [(existing_digest, 100), (name.encode().hex()[:64].ljust(64, "b"), 200)]

    requirements = setup.compute_download_requirements(
        ollama_models=[{"name": "qwen3-vl:4b"}],
        whisper_ready=False,
        whisper_file_sizes={"model.bin": 500, "config.json": 10, "tokenizer.json": 20, "vocabulary.json": 10},
        manifest_loader=manifest,
        whisper_dir=tmp_path / "whisper",
        ollama_dir=model_dir,
        ollama_installed=True,
    )
    assert set(loaded) == {"deepseek-r1:8b", "qwen2.5:3b"}
    ollama_requirement = next(item for item in requirements if "Ollama" in item.reason)
    whisper_requirement = next(item for item in requirements if "Whisper" in item.reason)
    assert ollama_requirement.bytes_required == 400
    assert whisper_requirement.bytes_required == 540


def test_ollama_blob_with_matching_name_and_size_but_wrong_hash_is_not_reused(tmp_path):
    blobs = tmp_path / "ollama" / "models" / "blobs"
    blobs.mkdir(parents=True)
    expected = b"good"
    digest = hashlib.sha256(expected).hexdigest()
    (blobs / f"sha256-{digest}").write_bytes(b"evil")

    assert setup._verified_ollama_blobs(blobs.parent, [(digest, len(expected))]) == {}


def test_ollama_install_space_is_checked_on_local_appdata_drive(tmp_path, monkeypatch):
    install_root = tmp_path / "windows-user" / "AppData" / "Local"
    monkeypatch.setenv("LOCALAPPDATA", str(install_root))
    monkeypatch.delenv("ProgramFiles", raising=False)
    requirements = setup.compute_download_requirements(
        ollama_models=[{"name": "deepseek-r1:8b"}, {"name": "qwen3-vl:4b"}, {"name": "qwen2.5:3b"}],
        whisper_ready=True,
        ollama_installed=False,
        manifest_loader=lambda _name: [],
    )
    assert len(requirements) == 1
    assert requirements[0].path == install_root / "Programs" / "Ollama"


def test_disk_check_reports_bilingual_required_and_available_space(tmp_path, monkeypatch):
    monkeypatch.setattr(setup.shutil, "disk_usage", lambda _path: SimpleNamespace(free=100, total=1000, used=900))
    with pytest.raises(setup.InsufficientDiskSpace) as error:
        setup.check_disk_space([setup.DiskRequirement(tmp_path, 500, "weights")], reserve_bytes=0)
    message = str(error.value)
    assert "Insufficient free disk space" in message
    assert "المساحة الحرة غير كافية" in message
    assert "required / المطلوب" in message
    assert "available / المتاح" in message
    assert str(tmp_path) in message


def test_whisper_weights_require_all_core_files(tmp_path):
    assert setup.has_whisper_weights(tmp_path) is False
    (tmp_path / "model.bin").write_bytes(b"model")
    (tmp_path / "config.json").write_text("{}", encoding="utf-8")
    assert setup.has_whisper_weights(tmp_path) is False
    (tmp_path / "tokenizer.json").write_text("{}", encoding="utf-8")
    assert setup.has_whisper_weights(tmp_path) is False
    (tmp_path / "vocabulary.json").write_text("{}", encoding="utf-8")
    assert setup.has_whisper_weights(tmp_path) is True


def test_whisper_download_reports_aggregate_bytes_across_required_files(monkeypatch, tmp_path):
    from types import ModuleType

    class FakeTqdm:
        def __init__(self, *args, **kwargs):
            self.desc = kwargs.get("desc", "")
            self.total = kwargs.get("total")
            self.n = 0

        def update(self, amount=1):
            self.n += amount

    def fake_snapshot_download(**kwargs):
        progress_type = kwargs["tqdm_class"]
        progress_type(total=100, desc="model.bin").update(50)
        progress_type(total=10, desc="config.json").update(10)
        return str(tmp_path)

    hub = ModuleType("huggingface_hub")
    hub.snapshot_download = fake_snapshot_download
    hub_utils = ModuleType("huggingface_hub.utils")
    hub_utils.tqdm = FakeTqdm
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setitem(sys.modules, "huggingface_hub.utils", hub_utils)
    reports = []

    result = setup._snapshot_download(
        tmp_path,
        report=lambda *event: reports.append(event),
        file_sizes={"model.bin": 100, "config.json": 10},
    )

    assert result == tmp_path
    byte_reports = [(event[2], event[3]) for event in reports if event[3] == 110]
    assert byte_reports == [(0, 110), (50, 110), (60, 110), (110, 110)]


def test_whisper_download_retries_network_failure_without_forcing_a_fresh_download(monkeypatch, tmp_path):
    from types import ModuleType

    class FakeTqdm:
        def __init__(self, *args, **kwargs):
            self.desc = kwargs.get("desc", "")
            self.n = 0

        def update(self, amount=1):
            self.n += amount

    calls = []

    def fake_snapshot_download(**kwargs):
        calls.append(kwargs)
        assert kwargs["max_workers"] == 2
        assert kwargs["etag_timeout"] == setup.HF_DOWNLOAD_TIMEOUT_SECONDS
        if len(calls) == 1:
            raise ConnectionError("temporary network interruption")
        return str(tmp_path)

    hub = ModuleType("huggingface_hub")
    hub.snapshot_download = fake_snapshot_download
    hub_utils = ModuleType("huggingface_hub.utils")
    hub_utils.tqdm = FakeTqdm
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setitem(sys.modules, "huggingface_hub.utils", hub_utils)
    monkeypatch.setattr(setup.time, "sleep", lambda _seconds: None)
    reports = []

    result = setup._snapshot_download(
        tmp_path,
        report=lambda *event: reports.append(event),
        file_sizes={"model.bin": 100},
        force_download=True,
    )

    assert result == tmp_path
    assert len(calls) == 2
    assert calls[0]["force_download"] is True
    assert calls[1]["force_download"] is False
    assert calls[1]["local_dir"] == calls[0]["local_dir"]
    assert any("resuming automatically" in event[1] for event in reports)


def test_whisper_download_does_not_retry_permanent_http_errors(monkeypatch, tmp_path):
    from types import ModuleType

    class FakeTqdm:
        def __init__(self, *args, **kwargs):
            self.desc = kwargs.get("desc", "")
            self.n = 0

        def update(self, amount=1):
            self.n += amount

    class NotFoundError(Exception):
        response = SimpleNamespace(status_code=404)

    calls = []

    def fake_snapshot_download(**_kwargs):
        calls.append(True)
        raise NotFoundError("missing repository")

    hub = ModuleType("huggingface_hub")
    hub.snapshot_download = fake_snapshot_download
    hub_utils = ModuleType("huggingface_hub.utils")
    hub_utils.tqdm = FakeTqdm
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setitem(sys.modules, "huggingface_hub.utils", hub_utils)

    with pytest.raises(setup.SetupError, match="HTTP 404"):
        setup._snapshot_download(
            tmp_path,
            report=lambda *_event: None,
            file_sizes={"model.bin": 100},
        )

    assert len(calls) == 1


def test_whisper_download_does_not_retry_unclassified_local_errors(monkeypatch, tmp_path):
    from types import ModuleType

    class FakeTqdm:
        def __init__(self, *args, **kwargs):
            self.desc = kwargs.get("desc", "")
            self.n = 0

        def update(self, amount=1):
            self.n += amount

    calls = []

    def fake_snapshot_download(**_kwargs):
        calls.append(True)
        raise RuntimeError("invalid local download configuration")

    hub = ModuleType("huggingface_hub")
    hub.snapshot_download = fake_snapshot_download
    hub_utils = ModuleType("huggingface_hub.utils")
    hub_utils.tqdm = FakeTqdm
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setitem(sys.modules, "huggingface_hub.utils", hub_utils)

    with pytest.raises(setup.SetupError, match="without retrying a non-network error"):
        setup._snapshot_download(
            tmp_path,
            report=lambda *_event: None,
            file_sizes={"model.bin": 100},
        )

    assert len(calls) == 1


def test_whisper_hub_metadata_is_limited_to_required_local_model_files(monkeypatch):
    monkeypatch.delenv("HF_HUB_DOWNLOAD_TIMEOUT", raising=False)
    siblings = [
        SimpleNamespace(rfilename=name, size=size)
        for name, size in {
            "README.md": 100,
            "config.json": 10,
            "model.bin": 500,
            "tokenizer.json": 20,
            "vocabulary.json": 30,
        }.items()
    ]

    class FakeHubApi:
        def model_info(self, **kwargs):
            assert kwargs == {"repo_id": setup.WHISPER_MODEL_REPO, "files_metadata": True}
            return SimpleNamespace(siblings=siblings)

    monkeypatch.setitem(sys.modules, "huggingface_hub", SimpleNamespace(HfApi=FakeHubApi))
    sizes = setup.whisper_repository_file_sizes()
    assert set(sizes) == set(setup.WHISPER_REQUIRED_FILES)
    assert "README.md" not in sizes
    assert sum(sizes.values()) == 560
    assert setup.os.environ["HF_HUB_DOWNLOAD_TIMEOUT"] == str(setup.HF_DOWNLOAD_TIMEOUT_SECONDS)


def _seed_setup_mocks(monkeypatch, tmp_path, client):
    state_file = tmp_path / "state.json"
    model_dir = tmp_path / "whisper" / "large-v3-turbo"
    monkeypatch.setattr(setup, "setup_state_path", lambda: state_file)
    monkeypatch.setattr(setup, "importlib_missing", lambda _module: False)
    monkeypatch.setattr(setup, "ollama_executable", lambda: tmp_path / "ollama.exe")
    monkeypatch.setattr(setup, "check_disk_space", lambda _requirements: [])
    monkeypatch.setattr(setup, "_snapshot_download", lambda destination, **_kwargs: _write_whisper_fixture(destination))
    sizes = {name: 1 for name in setup.WHISPER_REQUIRED_FILES}
    return state_file, model_dir, sizes


def _write_whisper_fixture(destination):
    destination.mkdir(parents=True, exist_ok=True)
    for name in setup.WHISPER_REQUIRED_FILES:
        (destination / name).write_bytes(b"x")
    return destination


class FakeClient:
    def __init__(self, initial=None, *, fail_first=False):
        self.names = list(initial or [])
        self.fail_first = fail_first
        self.pulls = []
        self.available = True

    def is_available(self):
        return self.available

    def list_models(self):
        return [{"name": name} for name in self.names]

    def pull_model(self, model, callback):
        self.pulls.append(model)
        if self.fail_first:
            self.fail_first = False
            raise ConnectionError("connection dropped")
        callback("pulling model", 100, 100)
        self.names.append(model)
        callback("success", None, None)


def test_setup_downloads_only_missing_models_and_loads_whisper_locally(tmp_path, monkeypatch):
    client = FakeClient(initial=["deepseek-r1:8b"])
    state_file, model_dir, sizes = _seed_setup_mocks(monkeypatch, tmp_path, client)
    events = []
    loaded_paths = []

    def loader(path):
        loaded_paths.append(path)
        return object()

    setup.run_first_run_setup(
        lambda *event: events.append(event),
        client=client,
        whisper_dir=model_dir,
        manifest_loader=lambda _name: [("c" * 64, 100)],
        file_size_loader=lambda: sizes,
        whisper_loader=loader,
    )

    assert client.pulls == ["qwen3-vl:4b", "qwen2.5:3b"]
    assert loaded_paths == [model_dir]
    assert setup.has_whisper_weights(model_dir)
    stored = json.loads(state_file.read_text(encoding="utf-8"))
    assert stored["status"] == "complete"
    assert stored["whisper_path"] == str(model_dir.resolve())
    assert set(stored["whisper_sha256"]) == set(setup.WHISPER_REQUIRED_FILES)
    assert stored["whisper_file_sizes"] == sizes
    emitted_stages = {event[0] for event in events}
    assert {"requirements", "storage", "ollama_detect", "ollama_install", "ollama_service",
            "deepseek", "vision", "translation", "whisper", "verification", "launch"} <= emitted_stages


def test_setup_failure_is_retryable_and_state_records_failed_attempt(tmp_path, monkeypatch):
    client = FakeClient(fail_first=True)
    state_file, model_dir, sizes = _seed_setup_mocks(monkeypatch, tmp_path, client)
    kwargs = dict(
        client=client,
        whisper_dir=model_dir,
        manifest_loader=lambda _name: [("d" * 64, 100)],
        file_size_loader=lambda: sizes,
        whisper_loader=lambda _path: object(),
    )

    with pytest.raises(ConnectionError, match="connection dropped"):
        setup.run_first_run_setup(lambda *_event: None, **kwargs)
    failed_state = json.loads(state_file.read_text(encoding="utf-8"))
    assert failed_state["status"] == "failed"
    assert failed_state["failed_stage"] == "deepseek"
    assert failed_state["attempt"] == 1

    setup.run_first_run_setup(lambda *_event: None, **kwargs)
    completed_state = json.loads(state_file.read_text(encoding="utf-8"))
    assert completed_state["status"] == "complete"
    assert completed_state["attempt"] == 2
    assert client.pulls.count("deepseek-r1:8b") == 2


def test_whisper_load_failure_forces_repair_on_retry(tmp_path, monkeypatch):
    client = FakeClient()
    state_file, model_dir, sizes = _seed_setup_mocks(monkeypatch, tmp_path, client)
    force_values = []
    monkeypatch.setattr(
        setup,
        "_snapshot_download",
        lambda destination, *, force_download=False, **_kwargs: (
            force_values.append(force_download), _write_whisper_fixture(destination)
        )[1],
    )
    load_count = 0

    def loader(_path):
        nonlocal load_count
        load_count += 1
        if load_count == 1:
            raise setup.SetupError("simulated corrupt local weights")
        return object()

    kwargs = dict(
        client=client,
        whisper_dir=model_dir,
        manifest_loader=lambda _name: [("e" * 64, 100)],
        file_size_loader=lambda: sizes,
        whisper_loader=loader,
    )
    with pytest.raises(setup.SetupError, match="corrupt local weights"):
        setup.run_first_run_setup(lambda *_event: None, **kwargs)
    assert json.loads(state_file.read_text(encoding="utf-8"))["failed_stage"] == "whisper"

    setup.run_first_run_setup(lambda *_event: None, **kwargs)
    assert force_values == [False, True]


def test_setup_ready_requires_real_files_models_and_a_complete_marker(tmp_path, monkeypatch):
    model_dir = tmp_path / "whisper"
    _write_whisper_fixture(model_dir)
    state_file = tmp_path / "state.json"
    monkeypatch.setattr(setup, "setup_state_path", lambda: state_file)
    monkeypatch.setattr(setup, "whisper_model_path", lambda: model_dir)
    client = FakeClient(initial=["deepseek-r1:8b", "qwen3-vl:4b", "qwen2.5:3b"])
    assert setup.setup_is_ready(client) is False
    state_file.write_text(json.dumps({
        "status": "complete",
        "whisper_model": setup.WHISPER_MODEL_NAME,
        "whisper_path": str(model_dir.resolve()),
        "whisper_file_sizes": {name: (model_dir / name).stat().st_size for name in setup.WHISPER_REQUIRED_FILES},
        "whisper_sha256": setup.whisper_sha256s(model_dir),
    }), encoding="utf-8")
    assert setup.setup_is_ready(client) is True
    (model_dir / "model.bin").write_bytes(b"y")
    assert setup.setup_is_ready(client) is False


def test_whisper_download_source_uses_public_ct2_conversion_not_missing_systran_path():
    assert setup.WHISPER_MODEL_REPO == "dropbox-dash/faster-whisper-large-v3-turbo"
    assert "Systran/faster-whisper-large-v3-turbo" not in setup.WHISPER_MODEL_REPO
