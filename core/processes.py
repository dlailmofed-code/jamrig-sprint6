from __future__ import annotations

import os
import signal
import subprocess
import threading
from dataclasses import dataclass


class CancellationRequested(RuntimeError):
    """Raised when the user requests cancellation of a managed command."""


@dataclass
class CancellationToken:
    _event: threading.Event

    @classmethod
    def create(cls) -> "CancellationToken":
        return cls(threading.Event())

    def cancel(self) -> None:
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()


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
            elapsed = 0.0
            while process.poll() is None:
                if self.token.is_cancelled():
                    self._terminate(process)
                    raise CancellationRequested("Cancellation requested while command was running")
                try:
                    process.wait(timeout=0.1)
                    break
                except subprocess.TimeoutExpired:
                    elapsed += 0.1
                    if timeout is not None and elapsed >= timeout:
                        self._terminate(process)
                        raise TimeoutError(f"Command timed out after {timeout}s")
            stdout, stderr = process.communicate()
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


def cancel_managed_processes() -> None:
    with _RUNNER_LOCK:
        runner = _DEFAULT_RUNNER
    runner.cancel()
