import json
import threading
import time

import pytest

from core.processes import CancellationRequested, CancellationToken
from engine.local_models import LocalOnlyError, OllamaLocalClient, validate_local_model_name


class FakeResponse:
    status = 200

    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body

    def __iter__(self):
        return iter(self.body.splitlines(keepends=True))


def test_ollama_client_rejects_non_loopback_endpoints():
    with pytest.raises(LocalOnlyError):
        OllamaLocalClient("https://example.com")
    with pytest.raises(LocalOnlyError):
        OllamaLocalClient("http://192.168.1.20:11434")


def test_cloud_model_tags_are_rejected():
    with pytest.raises(LocalOnlyError):
        validate_local_model_name("gpt-oss:20b-cloud")
    assert validate_local_model_name("qwen3-vl:4b") == "qwen3-vl:4b"


def test_pull_stream_reports_progress(monkeypatch):
    seen = {}
    response = FakeResponse(
        b'{"status":"pulling model","completed":50,"total":100}\n'
        b'{"status":"success"}\n'
    )

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["payload"] = json.loads(request.data.decode("utf-8"))
        return response

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    events = []
    OllamaLocalClient().pull_model("deepseek-r1:8b", lambda *event: events.append(event))

    assert seen["url"] == "http://127.0.0.1:11434/api/pull"
    assert seen["payload"] == {"model": "deepseek-r1:8b", "stream": True}
    assert events == [("pulling model", 50, 100), ("success", None, None)]


def test_pull_stream_without_success_is_reported_as_failure(monkeypatch):
    response = FakeResponse(b'{"status":"pulling model","completed":100,"total":100}\n')
    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout: response)

    with pytest.raises(RuntimeError, match="ended without a success response"):
        OllamaLocalClient().pull_model("deepseek-r1:8b")


def test_chat_uses_local_api_and_requests_immediate_unload(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse(b'{"message":{"content":"local response"}}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OllamaLocalClient().chat(
        "deepseek-r1:8b", [{"role": "user", "content": "hello"}], context_tokens=4096
    )

    assert result == "local response"
    assert seen["url"] == "http://127.0.0.1:11434/api/chat"
    assert seen["payload"]["keep_alive"] == 0
    assert seen["payload"]["options"]["num_ctx"] == 4096
    assert seen["payload"]["stream"] is False


def test_vision_analyzer_defaults_to_local_qwen_and_rejects_remote():
    from engine.vision import VisionAnalyzer

    analyzer = VisionAnalyzer()
    assert analyzer.model == "qwen3-vl:4b"
    with pytest.raises(LocalOnlyError):
        VisionAnalyzer(base_url="https://example.com/v1")


def test_model_unload_calls_local_generate_endpoint(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse(b'{"done":true}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    assert OllamaLocalClient().unload_model("qwen3-vl:4b") is True
    assert seen["url"] == "http://127.0.0.1:11434/api/generate"
    assert seen["payload"]["keep_alive"] == 0


def test_chat_cancellation_closes_in_flight_ollama_response(monkeypatch):
    token = CancellationToken.create()
    started = threading.Event()
    released = threading.Event()

    class BlockingResponse(FakeResponse):
        def read(self):
            started.set()
            released.wait(5)
            return b'{"message":{"content":"late response"}}'

        def close(self):
            released.set()

    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout: BlockingResponse(b""))
    client = OllamaLocalClient(cancellation_token=token)
    outcome = []

    def translate():
        try:
            client.chat("qwen2.5:3b", [{"role": "user", "content": "hello"}])
        except CancellationRequested:
            outcome.append("cancelled")

    worker = threading.Thread(target=translate)
    worker.start()
    assert started.wait(1)
    token.cancel()
    worker.join(1)

    assert not worker.is_alive()
    assert outcome == ["cancelled"]


def test_chat_cancellation_interrupts_retry_backoff(monkeypatch):
    token = CancellationToken.create()
    first_request = threading.Event()

    def unavailable(request, timeout):
        first_request.set()
        raise OSError("connection reset")

    monkeypatch.setattr("urllib.request.urlopen", unavailable)
    client = OllamaLocalClient(cancellation_token=token)
    outcome = []

    def translate():
        try:
            client.chat("qwen2.5:3b", [{"role": "user", "content": "hello"}])
        except CancellationRequested:
            outcome.append("cancelled")

    worker = threading.Thread(target=translate)
    worker.start()
    assert first_request.wait(1)
    started = time.monotonic()
    token.cancel()
    worker.join(0.5)

    assert not worker.is_alive()
    assert time.monotonic() - started < 0.5
    assert outcome == ["cancelled"]
