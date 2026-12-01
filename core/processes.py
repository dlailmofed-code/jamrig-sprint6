from __future__ import annotations

import os
import signal
import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import Callable


class CancellationRequested(RuntimeError):
    """Raised when the user requests cancellation of a managed command."""


@dataclass
class CancellationToken:
    _event: threading.Event
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _callbacks: set[Callable[[], None]] = field(default_factory=set)

    @classmethod
    def create(cls) -> "CancellationToken":
        return cls(threading.Event())

    def cancel(self) -> None:
        self._event.set()
        with self._lock:
            callbacks = tuple(self._callbacks)
            self._callbacks.clear()
        for callback in callbacks:
            try:
                callback()
            except Exception:
                pass

    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def wait(self, timeout: float | None = None) -> bool:
        return self._event.wait(timeout)

    def raise_if_cancelled(self) -> None:
        if self.is_cancelled():
            raise CancellationRequested("Cancellation requested")

    def add_cancel_callback(self, callback: Callable[[], None]) -> Callable[[], None]:
        with self._lock:
            if self._event.is_set():
                callback()
                return lambda: None
            self._callbacks.add(callback)
        def remove() -> None:
            with self._lock:
                self._callbacks.discard(callback)
        return remove


class ManagedProcessRunner:
    def __init__(self, token: CancellationToken | None = None):
        self.token = token or CancellationToken.create()
        self._children: set[subprocess.Popen] = set()
        self._lock = threading.Lock()

    def run(self, command: list[str], *, capture_output: bool = True, text: bool = True, timeout: float | None = None) -> subprocess.CompletedProcess:
        if self.token.is_cancelled():
            raise CancellationRequested("Cancellation requested before starting command")
        kwargs = {"stdout": subprocess.PIPE if capture_output else None, "stderr": subprocess.PIPE if capture_output else None, "text": text}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        process = subprocess.Popen(command, **kwargs)
        with self._lock:
            self._children.add(process)
        try:
            deadline = time.monotonic() + timeout if timeout is not None else None
            while True:
                if self.token.is_cancelled():
                    self._terminate(process)
                    process.communicate()
                    raise CancellationRequested("Cancellation requested while command was running")
                wait_timeout = 0.1
                if deadline is not None:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        self._terminate(process)
                        process.communicate()
                        raise TimeoutError(f"Command timed out after {timeout}s")
                    wait_timeout = min(wait_timeout, remaining)
                try:
                    stdout, stderr = process.communicate(timeout=wait_timeout)
                    break
                except subprocess.TimeoutExpired:
                    continue
            if self.token.is_cancelled():
                raise CancellationRequested("Cancellation requested while command was running")
            return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
        finally:
            with self._lock:
                self._children.discard(process)

    def cancel(self) -> None:
        self.token.cancel()
        with self._lock:
            for process in tuple(self._children):
                self._terminate(process)

    @staticmethod
    def _terminate(process: subprocess.Popen) -> None:
        if process.poll() is not None:
            return
        try:
            if os.name == "nt":
                process.send_signal(signal.CTRL_BREAK_EVENT)
                process.wait(timeout=2)
            else:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            try:
                process.kill()
                process.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                pass


_DEFAULT_RUNNER = ManagedProcessRunner()
_RUNNER_LOCK = threading.Lock()


def set_managed_runner(runner: ManagedProcessRunner | None) -> ManagedProcessRunner:
    """Install a per-job runner and return the previous process-wide runner."""
    global _DEFAULT_RUNNER
    with _RUNNER_LOCK:
        previous = _DEFAULT_RUNNER
        _DEFAULT_RUNNER = runner or ManagedProcessRunner()
        return previous


def run_managed(command: list[str], **kwargs) -> subprocess.CompletedProcess:
    with _RUNNER_LOCK:
        runner = _DEFAULT_RUNNER
    return runner.run(command, **kwargs)


def get_managed_cancellation_token() -> CancellationToken:
    with _RUNNER_LOCK:
        return _DEFAULT_RUNNER.token


def cancel_managed_processes() -> None:
    with _RUNNER_LOCK:
        runner = _DEFAULT_RUNNER
    runner.cancel()
