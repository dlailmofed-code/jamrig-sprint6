from __future__ import annotations

import json
import hashlib
import os
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from core.processes import CancellationRequested, CancellationToken, get_managed_cancellation_token


@contextmanager
def _model_pull_lock(model: str):
    """Use an OS file lock so separate JAMRIG processes cannot pull one model concurrently."""
    data_root = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".local" / "share"))
    lock_dir = data_root / "jamrig" / "locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_name = hashlib.sha256(model.casefold().encode("utf-8")).hexdigest() + ".lock"
    handle = (lock_dir / lock_name).open("a+b")
    acquired = False
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            if handle.read(1) == b"":
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                acquired = True
            except OSError as exc:
                raise RuntimeError(f"A download of {model} is already running.") from exc
        else:
            import fcntl
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
            except OSError as exc:
                raise RuntimeError(f"A download of {model} is already running.") from exc
        yield
    finally:
        if acquired:
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        handle.close()


DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"


@dataclass(frozen=True)
class LocalModelSpec:
    role: str
    name: str
    display_name: str
    approximate_download_gb: float
    notes: str


LOCAL_MODEL_CATALOG = (
    LocalModelSpec(
        role="text",
        name="deepseek-r1:8b",
        display_name="DeepSeek R1 8B (local text planner)",
        approximate_download_gb=5.2,
        notes="Start with a 4K context and run sequentially; actual VRAM use is higher than the file size.",
    ),
    LocalModelSpec(
        role="vision",
        name="qwen3-vl:4b",
        display_name="Qwen3-VL 4B (local scene vision)",
        approximate_download_gb=3.3,
        notes="Analyze a small batch of sampled frames; do not load alongside another large model on an 8 GB GPU.",
    ),
    LocalModelSpec(
        role="translation",
        name="qwen2.5:3b",
        display_name="Qwen 2.5 3B (local Arabic/English translation)",
        approximate_download_gb=1.9,
        notes="Optional local translation for captions and voice dubbing; model weights download only after confirmation.",
    ),
)


class LocalOnlyError(RuntimeError):
    """Raised when a request would leave the machine or use a cloud model."""


def validate_local_model_name(model: str) -> str:
    name = model.strip()
    if not name:
        raise ValueError("Model name cannot be empty")
    lowered = name.lower()
    if "cloud" in lowered:
        raise LocalOnlyError("Cloud model tags are disabled. Choose an on-device model without a cloud suffix.")
    return name


class OllamaLocalClient:
    """Small stdlib-only client for the Ollama API on this computer."""

    def __init__(
        self, base_url: str = DEFAULT_OLLAMA_URL, timeout: float = 30.0,
        cancellation_token: CancellationToken | None = None,
    ):
        parsed = urllib.parse.urlsplit(base_url.rstrip("/"))
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise LocalOnlyError("Local-only mode permits Ollama on localhost only.")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Ollama URL must not contain credentials, query, or fragment.")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.cancellation_token = cancellation_token

    def _token(self) -> CancellationToken:
        return self.cancellation_token or get_managed_cancellation_token()

    def _request(self, method: str, route: str, payload: dict | None = None, timeout: float | None = None):
        token = self._token()
        token.raise_if_cancelled()
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            f"{self.base_url}{route}",
            data=data,
            headers={"Content-Type": "application/json"} if data is not None else {},
            method=method,
        )
        try:
            response = urllib.request.urlopen(request, timeout=timeout or self.timeout)
            return _CancellableResponse(response, token)
        except urllib.error.URLError as exc:
            raise RuntimeError(
                "Ollama is not reachable on this PC. Install/start Ollama, then retry."
            ) from exc

    def is_available(self) -> bool:
        try:
            with self._request("GET", "/api/tags", timeout=min(self.timeout, 5.0)) as response:
                return response.status == 200
        except (OSError, RuntimeError):
            return False

    def list_models(self) -> list[dict]:
        with self._request("GET", "/api/tags") as response:
            payload = json.loads(response.read().decode("utf-8"))
        models = payload.get("models", [])
        return [
            model for model in models
            if "cloud" not in str(model.get("name", model.get("model", ""))).lower()
        ]

    def pull_model(
        self,
        model: str,
        progress_callback: Callable[[str, int | None, int | None], None] | None = None,
    ) -> None:
        model = validate_local_model_name(model)
        with _model_pull_lock(model):
            succeeded = False
            with self._request(
                "POST", "/api/pull", {"model": model, "stream": True}, timeout=60.0
            ) as response:
                for raw_line in response:
                    if not raw_line.strip():
                        continue
                    item = json.loads(raw_line.decode("utf-8"))
                    if item.get("error"):
                        raise RuntimeError(str(item["error"]))
                    if item.get("status") == "success":
                        succeeded = True
                    if progress_callback:
                        total = item.get("total")
                        completed = item.get("completed")
                        progress_callback(
                            str(item.get("status", "downloading")),
                            int(completed) if completed is not None else None,
                            int(total) if total is not None else None,
                        )
            if not succeeded:
                raise RuntimeError(f"Ollama pull for {model} ended without a success response.")

    def chat(
        self,
        model: str,
        messages: list[dict],
        *,
        json_schema: dict | None = None,
        temperature: float = 0.2,
        context_tokens: int = 4096,
        keep_alive: int | str = 0,
        timeout: float = 600.0,
    ) -> str:
        model = validate_local_model_name(model)
        payload: dict = {
            "model": model,
            "messages": messages,
            "stream": False,
            "keep_alive": keep_alive,
            "options": {"temperature": temperature, "num_ctx": context_tokens},
        }
        if json_schema is not None:
            payload["format"] = json_schema
        body = None
        last_error: Exception | None = None
        for attempt, wait in enumerate((0, 2, 5, 10, 20, 30, 60), 1):
            if wait:
                if self._token().wait(wait):
                    raise CancellationRequested("Ollama request cancelled during retry backoff")
            self._token().raise_if_cancelled()
            try:
                with self._request("POST", "/api/chat", payload, timeout=timeout) as response:
                    body = json.loads(response.read().decode("utf-8"))
                self._token().raise_if_cancelled()
                break
            except CancellationRequested:
                raise
            except (RuntimeError, OSError, ValueError) as exc:
                last_error = exc
        if body is None:
            raise RuntimeError("Ollama did not answer after several retries.") from last_error
        message = body.get("message") or {}
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Ollama returned an empty response.")
        return content.strip()

    def unload_model(self, model: str) -> bool:
        model = validate_local_model_name(model)
        try:
            with self._request(
                "POST", "/api/generate",
                {"model": model, "prompt": "", "stream": False, "keep_alive": 0},
                timeout=30.0,
            ) as response:
                response.read()
            return True
        except (OSError, RuntimeError, ValueError):
            return False


class _CancellableResponse:
    def __init__(self, response, token: CancellationToken):
        self.response = response
        self.token = token
        self._remove_callback = lambda: None
        self._remove_callback = token.add_cancel_callback(self.close)

    @property
    def status(self):
        return self.response.status

    def __enter__(self):
        self.token.raise_if_cancelled()
        return self

    def __exit__(self, *args):
        self.close()
        return False

    def close(self):
        self._remove_callback()
        close = getattr(self.response, "close", None)
        if close:
            close()

    def read(self, *args, **kwargs):
        self.token.raise_if_cancelled()
        return self.response.read(*args, **kwargs)

    def __iter__(self):
        self.token.raise_if_cancelled()
        return iter(self.response)
