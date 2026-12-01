import sys
import time

import pytest

from core.processes import CancellationRequested, CancellationToken, ManagedProcessRunner


def test_managed_process_runner_cancels_running_child():
    token = CancellationToken.create()
    runner = ManagedProcessRunner(token)
    result = []

    import threading
    def run_child():
        with pytest.raises(CancellationRequested):
            runner.run([sys.executable, "-c", "import time; time.sleep(30)"])
        result.append(True)

    thread = threading.Thread(target=run_child)
    thread.start()
    time.sleep(0.2)
    runner.cancel()
    thread.join(timeout=5)
    assert result == [True]
    assert not runner._children


def test_managed_process_runner_rejects_pre_cancelled_token():
    token = CancellationToken.create()
    token.cancel()
    with pytest.raises(CancellationRequested):
        ManagedProcessRunner(token).run([sys.executable, "-c", "print('no')"])
