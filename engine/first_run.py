from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from engine.local_models import LOCAL_MODEL_CATALOG, OllamaLocalClient

WHISPER_MODEL_NAME = "large-v3-turbo"
# Systran's requested Hub path currently returns 404. Dropbox's published
# CTranslate2 conversion is compatible with faster-whisper and publicly available.
WHISPER_MODEL_REPO = "dropbox-dash/faster-whisper-large-v3-turbo"
WHISPER_REQUIRED_FILES = ("config.json", "model.bin", "tokenizer.json", "vocabulary.json")
OLLAMA_INSTALLER_URL = "https://ollama.com/download/OllamaSetup.exe"
REGISTRY_URL = "https://registry.ollama.ai"
HF_URL = "https://huggingface.co"
SAFETY_RESERVE_BYTES = 2 * 1024**3
OLLAMA_MIN_INSTALL_BYTES = 4 * 1024**3
WHISPER_DOWNLOAD_ATTEMPTS = 4
WHISPER_DOWNLOAD_RETRY_DELAYS = (2, 5, 10)
HF_DOWNLOAD_TIMEOUT_SECONDS = 90
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", str(HF_DOWNLOAD_TIMEOUT_SECONDS))
MODEL_SETUP_STAGES = {
    "deepseek-r1:8b": "deepseek",
    "qwen3-vl:4b": "vision",
    "qwen2.5:3b": "translation",
}

StageCallback = Callable[[str, str, int | None, int | None], None]


class _ProgressSink:
    """Quiet tqdm destination that remains valid in GUI/frozen Windows builds."""

    encoding = "utf-8"

    def write(self, _value: str) -> int:
        return len(_value)

    def flush(self) -> None:
        return None

    def isatty(self) -> bool:
        return False


class SetupError(RuntimeError):
    """A user-actionable setup or verification failure."""


class InsufficientDiskSpace(SetupError):
    def __init__(self, problems: list[dict[str, int | str]]):
        self.problems = problems
        details = "\n".join(
            f"{p['path']}: required / المطلوب {format_bytes(int(p['required']))}; "
            f"available / المتاح {format_bytes(int(p['free']))}"
            for p in problems
        )
        super().__init__(f"Insufficient free disk space / المساحة الحرة غير كافية:\n{details}")


@dataclass(frozen=True)
class DiskRequirement:
    path: Path
    bytes_required: int
    reason: str


def user_data_dir() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "jamrig"
    return Path.home() / ".local" / "share" / "jamrig"


def whisper_model_path() -> Path:
    return user_data_dir() / "models" / "whisper" / WHISPER_MODEL_NAME


def setup_state_path() -> Path:
    return user_data_dir() / "setup-state.json"


def log_dir() -> Path:
    return user_data_dir() / "logs"


def _logger() -> logging.Logger:
    logger = logging.getLogger("jamrig.first_run")
    if not logger.handlers:
        directory = log_dir()
        directory.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(directory / "first-run.log", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s stage=%(stage)s model=%(model)s retry=%(retry)s %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_event(
    stage: str,
    message: str,
    *,
    model: str = "",
    exception: BaseException | None = None,
    retry: bool = False,
) -> None:
    logger = _logger()
    extra = {"stage": stage, "model": model, "retry": retry}
    if exception is None:
        logger.info(message, extra=extra)
    else:
        logger.exception("%s: %s", message, exception, extra=extra)


def format_bytes(value: int) -> str:
    amount = float(max(0, value))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} TB"


def ollama_models_dir() -> Path:
    override = os.environ.get("OLLAMA_MODELS", "").strip()
    if override:
        return Path(os.path.expandvars(override)).expanduser()
    return Path.home() / ".ollama" / "models"


def ollama_install_dir() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app_data:
        return Path(local_app_data) / "Programs" / "Ollama"
    program_files = os.environ.get("ProgramFiles", "").strip()
    if program_files:
        return Path(program_files) / "Ollama"
    return Path.home() / "Programs" / "Ollama"


def canonical_model_name(name: str) -> str:
    value = name.strip().casefold()
    if ":" not in value:
        value += ":latest"
    return value


def installed_model_names(models: list[dict]) -> set[str]:
    result: set[str] = set()
    for item in models:
        value = str(item.get("name", item.get("model", ""))).strip()
        if value:
            result.add(canonical_model_name(value))
    return result


def missing_required_models(models: list[dict]) -> list[str]:
    names = installed_model_names(models)
    return [spec.name for spec in LOCAL_MODEL_CATALOG if canonical_model_name(spec.name) not in names]


def has_whisper_weights(
    path: str | Path | None = None,
    *,
    expected_sizes: dict[str, int] | None = None,
    expected_sha256: dict[str, str] | None = None,
) -> bool:
    model_dir = Path(path) if path is not None else whisper_model_path()
    try:
        if not model_dir.is_dir():
            return False
        for name in WHISPER_REQUIRED_FILES:
            file_path = model_dir / name
            if not file_path.is_file() or file_path.stat().st_size <= 0:
                return False
            if expected_sizes is not None and file_path.stat().st_size != expected_sizes.get(name):
                return False
            if expected_sha256 is not None:
                expected_digest = expected_sha256.get(name)
                if not isinstance(expected_digest, str) or _sha256_file(file_path) != expected_digest:
                    return False
        return True
    except OSError:
        return False


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def whisper_sha256s(path: str | Path | None = None) -> dict[str, str]:
    model_dir = Path(path) if path is not None else whisper_model_path()
    if not has_whisper_weights(model_dir):
        raise SetupError(f"Whisper model files are incomplete at {model_dir}")
    return {name: _sha256_file(model_dir / name) for name in WHISPER_REQUIRED_FILES}


def _http_json(url: str, *, timeout: float = 20.0, headers: dict[str, str] | None = None) -> dict:
    request_headers = {"User-Agent": "jamrig-first-run/1.0"}
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
        raise SetupError(f"Could not read official download metadata from {url}: {exc}") from exc
    if not isinstance(payload, dict):
        raise SetupError(f"Invalid download metadata from {url}")
    return payload


def ollama_manifest(name: str) -> dict:
    repository, separator, tag = name.partition(":")
    if not separator:
        tag = "latest"
    if "/" not in repository:
        repository = f"library/{repository}"
    url = f"{REGISTRY_URL}/v2/{urllib.parse.quote(repository, safe='/')}/manifests/{urllib.parse.quote(tag, safe='')}"
    return _http_json(url, headers={"Accept": "application/vnd.docker.distribution.manifest.v2+json"})


def ollama_manifest_layers(name: str) -> list[tuple[str, int]]:
    document = ollama_manifest(name)
    layers = document.get("layers")
    if not isinstance(layers, list) or not layers:
        raise SetupError(f"The Ollama registry returned no layer sizes for {name}")
    result: list[tuple[str, int]] = []
    for layer in layers:
        digest = str(layer.get("digest", ""))
        size = layer.get("size")
        if not digest.startswith("sha256:") or not isinstance(size, int) or size <= 0:
            raise SetupError(f"Invalid Ollama layer metadata for {name}")
        result.append((digest.removeprefix("sha256:"), size))
    return result


def whisper_repository_file_sizes(repo_id: str = WHISPER_MODEL_REPO) -> dict[str, int]:
    """Read file sizes from the Hugging Face Hub API; never substitute catalog guesses."""
    # Metadata is fetched before snapshot_download, so configure Hub's HTTP read
    # timeout before its first import in the normal first-run sequence.
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", str(HF_DOWNLOAD_TIMEOUT_SECONDS))
    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise SetupError("huggingface_hub is missing from this JAMRIG build") from exc
    try:
        info = HfApi().model_info(repo_id=repo_id, files_metadata=True)
    except Exception as exc:
        raise SetupError(f"Could not verify Whisper model metadata for {repo_id}: {exc}") from exc
    result: dict[str, int] = {}
    for sibling in getattr(info, "siblings", []):
        name = getattr(sibling, "rfilename", None)
        size = getattr(sibling, "size", None)
        if isinstance(name, str) and isinstance(size, int) and size >= 0:
            result[name] = size
    missing = set(WHISPER_REQUIRED_FILES) - result.keys()
    if missing:
        raise SetupError(f"Whisper repository is missing required files: {', '.join(sorted(missing))}")
    return {name: result[name] for name in WHISPER_REQUIRED_FILES}


def _nearest_existing(path: Path) -> Path:
    probe = path.expanduser()
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    return probe


def _volume_key(path: Path) -> str:
    resolved = _nearest_existing(path).resolve()
    if os.name == "nt":
        drive = resolved.drive.casefold()
        return drive or str(resolved)
    return str(resolved.anchor or "/")


def _verified_ollama_blobs(
    path: Path,
    expected_layers: list[tuple[str, int]] | None = None,
) -> dict[str, int]:
    blobs = path / "blobs"
    if not blobs.is_dir():
        return {}
    result: dict[str, int] = {}
    layers = expected_layers or []
    for digest, expected_size in layers:
        candidate = blobs / f"sha256-{digest}"
        try:
            if (
                candidate.is_file()
                and len(digest) == 64
                and candidate.stat().st_size == expected_size
                and _sha256_file(candidate) == digest
            ):
                result[digest] = expected_size
        except OSError:
            continue
    return result


def _existing_whisper_bytes(model_dir: Path, file_sizes: dict[str, int]) -> int:
    total = 0
    for relative_name, expected_size in file_sizes.items():
        path = model_dir / relative_name
        try:
            if path.is_file() and path.stat().st_size == expected_size:
                total += expected_size
        except OSError:
            continue
    return total


def _aggregate_requirements(requirements: list[DiskRequirement]) -> list[DiskRequirement]:
    combined: dict[str, DiskRequirement] = {}
    for requirement in requirements:
        key = _volume_key(requirement.path)
        prior = combined.get(key)
        if prior:
            combined[key] = DiskRequirement(prior.path, prior.bytes_required + requirement.bytes_required, f"{prior.reason}, {requirement.reason}")
        else:
            combined[key] = requirement
    return list(combined.values())


def check_disk_space(requirements: list[DiskRequirement], *, reserve_bytes: int = SAFETY_RESERVE_BYTES) -> list[dict[str, int | str]]:
    problems: list[dict[str, int | str]] = []
    for requirement in _aggregate_requirements(requirements):
        probe = _nearest_existing(requirement.path)
        try:
            free = shutil.disk_usage(probe).free
        except OSError as exc:
            raise SetupError(f"Could not inspect free space for {requirement.path}: {exc}") from exc
        required = requirement.bytes_required + max(reserve_bytes, int(requirement.bytes_required * 0.10))
        if free < required:
            problems.append({"path": str(requirement.path), "free": free, "required": required})
    if problems:
        raise InsufficientDiskSpace(problems)
    return [
        {"path": str(item.path), "free": shutil.disk_usage(_nearest_existing(item.path)).free,
         "required": item.bytes_required + max(reserve_bytes, int(item.bytes_required * 0.10))}
        for item in _aggregate_requirements(requirements)
    ]


def compute_download_requirements(
    *,
    ollama_models: list[dict],
    whisper_ready: bool,
    whisper_file_sizes: dict[str, int] | None = None,
    manifest_loader: Callable[[str], list[tuple[str, int]]] = ollama_manifest_layers,
    whisper_dir: Path | None = None,
    ollama_dir: Path | None = None,
    ollama_installed: bool = True,
    whisper_force_download: bool = False,
) -> list[DiskRequirement]:
    model_dir = ollama_dir or ollama_models_dir()
    local_whisper = whisper_dir or whisper_model_path()
    required: list[DiskRequirement] = []
    requested_layers: dict[str, int] = {}
    for name in missing_required_models(ollama_models):
        for digest, size in manifest_loader(name):
            requested_layers[digest] = size
    known_blobs = _verified_ollama_blobs(model_dir, list(requested_layers.items()))
    absent_layers = {
        digest: size for digest, size in requested_layers.items()
        if known_blobs.get(digest) != size
    }
    if absent_layers:
        required.append(DiskRequirement(model_dir, sum(absent_layers.values()), "Ollama model weights"))
    if not whisper_ready:
        sizes = whisper_file_sizes if whisper_file_sizes is not None else whisper_repository_file_sizes()
        total = sum(sizes.values())
        already_present = 0 if whisper_force_download else _existing_whisper_bytes(local_whisper, sizes)
        remaining = max(0, total - already_present)
        if remaining:
            required.append(DiskRequirement(local_whisper, remaining, "Whisper model files"))
    if not ollama_installed:
        required.append(DiskRequirement(ollama_install_dir(), OLLAMA_MIN_INSTALL_BYTES, "Ollama application (official minimum)"))
    return required


def ollama_executable() -> Path | None:
    candidates: list[Path] = []
    found = shutil.which("ollama.exe" if os.name == "nt" else "ollama")
    if found:
        candidates.append(Path(found))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "Programs" / "Ollama" / "ollama.exe")
    program_files = os.environ.get("ProgramFiles")
    if program_files:
        candidates.append(Path(program_files) / "Ollama" / "ollama.exe")
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def start_ollama_service(client: OllamaLocalClient, *, timeout: float = 180.0) -> None:
    if client.is_available():
        return
    executable = ollama_executable()
    if executable is None:
        raise SetupError("Ollama is not installed. Install it from the official OllamaSetup.exe and retry.")
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        subprocess.Popen(
            [str(executable), "serve"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
            start_new_session=(os.name != "nt"),
        )
    except OSError as exc:
        raise SetupError(f"Could not start the local Ollama service: {exc}") from exc
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if client.is_available():
            return
        time.sleep(1)
    raise SetupError("Ollama is installed but its local API did not respond at http://127.0.0.1:11434/api/tags")


def run_ollama_installer(script_path: Path) -> None:
    if os.name != "nt":
        raise SetupError("Automatic Ollama installation is supported only on Windows")
    if not script_path.is_file():
        raise SetupError(f"Bundled Ollama installation script was not found: {script_path}")
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise SetupError("Windows PowerShell was not found; install Ollama from the official Ollama website, then retry")
    command = [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_path)]
    result = subprocess.run(command, check=False)
    if result.returncode != 0:
        raise SetupError(f"Ollama installer verification or installation failed with exit code {result.returncode}")


def _find_install_script() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "install_ollama.ps1"
    return Path(__file__).resolve().parents[1] / "installer" / "install_ollama.ps1"


def _ensure_ollama(client: OllamaLocalClient, report: StageCallback) -> None:
    if client.is_available():
        report("ollama_detect", "Ollama API is already running", 100, 100)
        report("ollama_install", "Ollama already installed", 100, 100)
        report("ollama_service", "running", 100, 100)
        return
    if ollama_executable() is None:
        report("ollama_install", "installing", 0, None)
        run_ollama_installer(_find_install_script())
        report("ollama_install", "installed and Authenticode-verified", 100, 100)
    else:
        report("ollama_install", "Ollama already installed", 100, 100)
    report("ollama_detect", "Ollama executable detected", 100, 100)
    report("ollama_service", "starting", 0, None)
    start_ollama_service(client)
    report("ollama_service", "running", 100, 100)


def _snapshot_download(
    destination: Path,
    *,
    report: StageCallback,
    file_sizes: dict[str, int],
    force_download: bool = False,
) -> Path:
    # Hugging Face reads this environment-backed setting during import.
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", str(HF_DOWNLOAD_TIMEOUT_SECONDS))
    try:
        from huggingface_hub import snapshot_download
        from huggingface_hub.utils import tqdm as hf_tqdm
    except ImportError as exc:
        raise SetupError("huggingface_hub is missing from this JAMRIG build") from exc

    expected_total = sum(max(0, int(size)) for size in file_sizes.values())
    downloaded_by_file: dict[str, int] = {}
    if not force_download:
        for name, expected_size in file_sizes.items():
            path = destination / name
            try:
                if path.is_file() and path.stat().st_size == expected_size:
                    downloaded_by_file[name] = expected_size
            except OSError:
                continue

    class ProgressTqdm(hf_tqdm):
        def __init__(self, *args, **kwargs):
            self._desc = str(kwargs.get("desc", "Whisper"))
            # In GUI and PyInstaller builds sys.stderr can be None. Hugging
            # Face's tqdm defaults to stderr, so use a no-op stream; progress
            # is reported through the explicit callback below instead.
            if kwargs.get("file") is None:
                kwargs["file"] = _ProgressSink()
            super().__init__(*args, **kwargs)
            self._filename = next(
                (name for name in file_sizes if name.casefold() in self._desc.casefold()),
                None,
            )

        def update(self, n=1):
            result = super().update(n)
            if self._filename:
                expected_size = int(file_sizes[self._filename])
                downloaded_by_file[self._filename] = min(expected_size, max(0, int(self.n)))
                completed = sum(downloaded_by_file.values())
                report(
                    "whisper",
                    f"Downloading {self._filename}",
                    completed,
                    expected_total,
                )
            return result

    destination.mkdir(parents=True, exist_ok=True)
    report(
        "whisper",
        "Downloading local Whisper weights",
        sum(downloaded_by_file.values()),
        expected_total,
    )
    last_error: Exception | None = None
    for attempt in range(1, WHISPER_DOWNLOAD_ATTEMPTS + 1):
        try:
            result = snapshot_download(
                repo_id=WHISPER_MODEL_REPO,
                repo_type="model",
                local_dir=str(destination),
                allow_patterns=list(file_sizes),
                # Force a clean repair only on the first attempt. Later attempts
                # reuse Hub's partial-download state and resume interrupted files.
                force_download=force_download and attempt == 1,
                etag_timeout=HF_DOWNLOAD_TIMEOUT_SECONDS,
                max_workers=2,
                tqdm_class=ProgressTqdm,
            )
            break
        except Exception as exc:
            last_error = exc
            response = getattr(exc, "response", None)
            status_code = getattr(response, "status_code", None)
            retryable_http = status_code in {408, 425, 429} or (
                isinstance(status_code, int) and status_code >= 500
            )
            if status_code is not None and not retryable_http:
                raise SetupError(f"Whisper download was rejected by Hugging Face (HTTP {status_code}): {exc}") from exc
            try:
                from requests.exceptions import ConnectionError as RequestsConnectionError
                from requests.exceptions import Timeout as RequestsTimeout
            except ImportError:
                RequestsConnectionError = ConnectionError
                RequestsTimeout = TimeoutError
            retryable_network = isinstance(
                exc,
                (ConnectionError, TimeoutError, urllib.error.URLError, RequestsConnectionError, RequestsTimeout),
            )
            if status_code is None and not retryable_network:
                raise SetupError(f"Whisper download failed without retrying a non-network error: {exc}") from exc
            if attempt >= WHISPER_DOWNLOAD_ATTEMPTS:
                raise SetupError(
                    f"Whisper download failed after {attempt} attempts; partial files are preserved for retry: {exc}"
                ) from exc
            delay = WHISPER_DOWNLOAD_RETRY_DELAYS[min(attempt - 1, len(WHISPER_DOWNLOAD_RETRY_DELAYS) - 1)]
            report(
                "whisper",
                f"Temporary download error; resuming automatically ({attempt}/{WHISPER_DOWNLOAD_ATTEMPTS}) in {delay}s: {exc}",
                sum(downloaded_by_file.values()),
                expected_total,
            )
            time.sleep(delay)
    else:
        raise SetupError(f"Whisper download failed: {last_error}") from last_error
    report("whisper", "Whisper weights downloaded", expected_total, expected_total)
    return Path(result)


def load_whisper_from_local(path: str | Path, *, device: str = "cpu") -> object:
    model_dir = Path(path)
    if not has_whisper_weights(model_dir):
        missing = [name for name in WHISPER_REQUIRED_FILES if not (model_dir / name).is_file()]
        raise SetupError(f"Whisper weights are incomplete at {model_dir}; missing: {', '.join(missing)}")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SetupError("faster-whisper is missing from this JAMRIG build") from exc
    try:
        return WhisperModel(str(model_dir), device=device, compute_type="int8")
    except Exception as exc:
        raise SetupError(f"Could not load the local Whisper model from {model_dir}: {exc}") from exc


def _run_setup(
    report: StageCallback,
    *,
    client: OllamaLocalClient | None = None,
    install_script: Path | None = None,
    whisper_dir: Path | None = None,
    manifest_loader: Callable[[str], list[tuple[str, int]]] = ollama_manifest_layers,
    file_size_loader: Callable[[], dict[str, int]] | None = None,
    whisper_loader: Callable[[str | Path], object] = load_whisper_from_local,
) -> None:
    client = client or OllamaLocalClient()
    file_size_loader = file_size_loader or whisper_repository_file_sizes
    whisper_dir = whisper_dir or whisper_model_path()
    state_file = setup_state_path()
    state_file.parent.mkdir(parents=True, exist_ok=True)
    lock_path = state_file.with_suffix(".lock")
    lock_handle = lock_path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            lock_handle.seek(0)
            if lock_handle.read(1) == b"":
                lock_handle.write(b"0")
                lock_handle.flush()
            lock_handle.seek(0)
            msvcrt.locking(lock_handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        lock_handle.close()
        raise SetupError("Another JAMRIG setup is already running. Close it, then retry.") from exc
    attempt = 1
    prior_state: dict = {}
    try:
        prior_state = json.loads(state_file.read_text(encoding="utf-8"))
        if not isinstance(prior_state, dict):
            prior_state = {}
        attempt = int(prior_state.get("attempt", 0)) + 1
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        pass
    active_stage = "setup"
    progress_sink = report

    def report(stage: str, status: str, completed: int | None, total: int | None) -> None:
        nonlocal active_stage
        active_stage = stage
        model = next((name for name, key in MODEL_SETUP_STAGES.items() if key == stage), "")
        log_event(stage, status, model=model, retry=attempt > 1)
        progress_sink(stage, status, completed, total)

    try:
        state_file.write_text(json.dumps({
            "schema": 1,
            "status": "running",
            "attempt": attempt,
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        log_event("setup", f"setup attempt {attempt} started", retry=attempt > 1)
        report("requirements", "checking", 0, None)
        if os.name == "nt" and (sys.maxsize < 2**32 or sys.version_info < (3, 11)):
            raise SetupError("JAMRIG requires Windows x64 and its bundled Python 3.11 runtime")
        if importlib_missing("faster_whisper"):
            raise SetupError("faster-whisper is unavailable in this build")
        report("requirements", "complete", 100, 100)

        report("storage", "checking", 0, None)
        installed = client.list_models() if client.is_available() else []
        files = file_size_loader()
        prior_whisper_hashes = prior_state.get("whisper_sha256")
        valid_sizes = has_whisper_weights(whisper_dir, expected_sizes=files)
        whisper_ready = has_whisper_weights(
            whisper_dir,
            expected_sizes=files,
            expected_sha256=prior_whisper_hashes if isinstance(prior_whisper_hashes, dict) else None,
        )
        whisper_force_download = (
            valid_sizes and not whisper_ready
        ) or (
            prior_state.get("status") == "failed"
            and prior_state.get("failed_stage") == "whisper"
            and valid_sizes
        )
        if whisper_force_download:
            whisper_ready = False
        ollama_installed = ollama_executable() is not None
        requirements = compute_download_requirements(
            ollama_models=installed,
            whisper_ready=whisper_ready,
            whisper_file_sizes=files,
            manifest_loader=manifest_loader,
            whisper_dir=whisper_dir,
            ollama_installed=ollama_installed,
            whisper_force_download=whisper_force_download,
        )
        space = check_disk_space(requirements)
        for item in space:
            log_event("storage", f"free={item['free']} required={item['required']} path={item['path']}")
        report("storage", "complete", 100, 100)

        report("ollama_detect", "checking", 0, None)
        if install_script is not None and ollama_executable() is None and not client.is_available():
            report("ollama_install", "installing", 0, None)
            run_ollama_installer(install_script)
            report("ollama_install", "installed and Authenticode-verified", 100, 100)
        _ensure_ollama(client, report)

        installed = client.list_models()
        missing = missing_required_models(installed)
        for index, model_name in enumerate(missing, start=1):
            stage = MODEL_SETUP_STAGES.get(model_name, "ollama_models")
            report(stage, f"Downloading {model_name}", 0, None)
            log_event("ollama_models", "model pull started", model=model_name)

            def progress(status: str, completed: int | None, total: int | None) -> None:
                report(stage, f"{model_name}: {status}", completed, total)

            client.pull_model(model_name, progress)
            remaining = missing_required_models(client.list_models())
            if model_name in remaining:
                raise SetupError(f"Ollama pull ended but {model_name} is missing from /api/tags")
            report(stage, f"{model_name} verified ({index}/{len(missing)})", 100, 100)
            log_event("ollama_models", "model pull verified in /api/tags", model=model_name)

        final_names = installed_model_names(client.list_models())
        for model_name, stage in MODEL_SETUP_STAGES.items():
            if canonical_model_name(model_name) in final_names and model_name not in missing:
                report(stage, f"{model_name} already installed", 100, 100)

        if not whisper_ready:
            report("whisper", "Downloading local Whisper weights", 0, None)
            _snapshot_download(
                whisper_dir,
                report=report,
                file_sizes=files,
                force_download=whisper_force_download,
            )
        if not has_whisper_weights(whisper_dir, expected_sizes=files):
            raise SetupError(f"Whisper model files are incomplete at {whisper_dir}")
        report("whisper", "Verifying local Whisper load", 90, 100)
        model = whisper_loader(whisper_dir)
        del model
        report("whisper", "Local Whisper model loaded successfully", 100, 100)

        report("verification", "checking", 0, None)
        final_models = client.list_models()
        missing = missing_required_models(final_models)
        if missing:
            raise SetupError(f"Required Ollama models are missing: {', '.join(missing)}")
        if not has_whisper_weights(whisper_dir, expected_sizes=files):
            raise SetupError("Whisper verification failed: required files are missing")
        whisper_hashes = whisper_sha256s(whisper_dir)
        state = {
            "schema": 1,
            "status": "complete",
            "attempt": attempt,
            "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "models": sorted(installed_model_names(final_models)),
            "whisper_model": WHISPER_MODEL_NAME,
            "whisper_repo": WHISPER_MODEL_REPO,
            "whisper_path": str(whisper_dir.resolve()),
            "whisper_file_sizes": files,
            "whisper_sha256": whisper_hashes,
        }
        state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        report("verification", "complete", 100, 100)
        report("launch", "ready", 100, 100)
    except Exception as exc:
        log_event(active_stage, "setup failed", exception=exc, retry=attempt > 1)
        try:
            state_file.write_text(json.dumps({
                "schema": 1,
                "status": "failed",
                "attempt": attempt,
                "failed_stage": active_stage,
                "error": str(exc)[:4000],
                "failed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass
        raise
    finally:
        try:
            if os.name == "nt":
                import msvcrt
                lock_handle.seek(0)
                msvcrt.locking(lock_handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        lock_handle.close()


def importlib_missing(module_name: str) -> bool:
    try:
        __import__(module_name)
        return False
    except ImportError:
        return True


def setup_is_ready(client: OllamaLocalClient | None = None) -> bool:
    """Revalidate the real Ollama API and local model files; never trust the marker alone."""
    try:
        state = json.loads(setup_state_path().read_text(encoding="utf-8"))
        if not isinstance(state, dict):
            return False
        if state.get("status") != "complete":
            return False
        if state.get("whisper_model") != WHISPER_MODEL_NAME:
            return False
        if Path(state.get("whisper_path", "")).resolve() != whisper_model_path().resolve():
            return False
        if not has_whisper_weights(
            whisper_model_path(),
            expected_sizes=state.get("whisper_file_sizes"),
            expected_sha256=state.get("whisper_sha256"),
        ):
            return False
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return False
    client = client or OllamaLocalClient(timeout=3.0)
    try:
        if not client.is_available():
            return False
        if missing_required_models(client.list_models()):
            return False
        return True
    except Exception:
        return False


def run_first_run_setup(report: StageCallback, **kwargs) -> None:
    _run_setup(report, **kwargs)
