import os
import sys
import threading
import time

import pytest

from core.processes import CancellationRequested, CancellationToken, ManagedProcessRunner


def test_managed_process_runner_captures_large_stdout_and_stderr():
    size = 1_100_000
    child_code = (
        "import sys; "
        f"sys.stdout.write('o' * {size}); sys.stdout.flush(); "
        f"sys.stderr.write('e' * {size}); sys.stderr.flush()"
    )

    result = ManagedProcessRunner().run(
        [sys.executable, "-c", child_code], timeout=3
    )

    assert result.returncode == 0
    assert result.stdout == "o" * size
    assert result.stderr == "e" * size


def test_managed_process_runner_cancels_running_child():
    token = CancellationToken.create()
    runner = ManagedProcessRunner(token)
    result = []

    def run_child():
        with pytest.raises(CancellationRequested):
            runner.run([sys.executable, "-c", "import time; time.sleep(30)"])
        result.append(True)

    thread = threading.Thread(target=run_child)
    thread.start()
    time.sleep(0.2)
    cancel_started = time.monotonic()
    runner.cancel()
    thread.join(timeout=5)
    cancel_elapsed = time.monotonic() - cancel_started

    assert result == [True]
    assert cancel_elapsed < 3
    assert not runner._children


def test_managed_process_runner_timeout_kills_child(tmp_path):
    pid_file = tmp_path / "child.pid"
    completion_file = tmp_path / "child.finished"
    child_code = (
        "import os, pathlib, time; "
        f"pathlib.Path({str(pid_file)!r}).write_text(str(os.getpid())); "
        "time.sleep(30); "
        f"pathlib.Path({str(completion_file)!r}).write_text('finished')"
    )
    runner = ManagedProcessRunner()

    with pytest.raises(TimeoutError, match="timed out"):
        runner.run([sys.executable, "-c", child_code], timeout=0.3)

    child_pid = int(pid_file.read_text())
    assert not completion_file.exists()
    assert not runner._children
    if os.name != "nt":
        with pytest.raises(ProcessLookupError):
            os.kill(child_pid, 0)


def test_managed_process_runner_rejects_pre_cancelled_token():
    token = CancellationToken.create()
    token.cancel()
    with pytest.raises(CancellationRequested):
        ManagedProcessRunner(token).run([sys.executable, "-c", "print('no')"])
