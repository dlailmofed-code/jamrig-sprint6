import json

import engine.translation as translation_module
from engine.dubbing import select_voice
from engine.translation import prepare_caption_rows, translate_segments


class FakeClient:
    def __init__(self):
        self.calls = []

    def list_models(self):
        return [{"name": "qwen2.5:3b"}]

    def chat(self, model, messages, **kwargs):
        self.calls.append((model, messages, kwargs))
        language = "Arabic" if "Arabic" in messages[0]["content"] else "English"
        entries = [line for line in messages[1]["content"].splitlines() if line.strip()]
        suffix = "عربي" if language == "Arabic" else "English translation"
        return json.dumps({"translations": [f"{entry.split('. ', 1)[1]} [{suffix}]" for entry in entries]}, ensure_ascii=False)


def test_translate_segments_preserves_timing_and_uses_local_structured_chat():
    client = FakeClient()
    result = translate_segments(
        [{"start": 1.0, "end": 2.5, "text": "Good morning"}], "ar", client=client
    )
    assert result[0]["start"] == 1.0
    assert result[0]["text"] == "Good morning [عربي]"
    assert result[0]["source_text"] == "Good morning"
    assert result[0]["translated_text"] == "Good morning [عربي]"
    assert result[0]["translation_review_status"] == "needs_review"
    assert client.calls[0][0] == "qwen2.5:3b"
    assert client.calls[0][2]["json_schema"]["required"] == ["translations"]


def test_bilingual_captions_keep_source_and_translate_each_segment_oppositely():
    client = FakeClient()
    rows = [
        {"start": 0.0, "end": 1.0, "text": "مرحبا"},
        {"start": 1.0, "end": 2.0, "text": "Hello"},
    ]
    result = prepare_caption_rows(rows, "bilingual", client=client)
    assert result[0]["text"].splitlines() == ["مرحبا", "مرحبا [English translation]"]
    assert result[1]["text"].splitlines() == ["Hello [عربي]", "Hello"]
    assert len(client.calls) == 2


def test_source_caption_mode_does_not_call_translation_model():
    client = FakeClient()
    rows = [{"start": 0, "end": 1, "text": "Original words"}]
    assert prepare_caption_rows(rows, "source", client=client) == rows
    assert client.calls == []


def test_target_script_that_matches_source_is_preserved_without_model_rewrite():
    client = FakeClient()
    rows = [{"start": 0, "end": 1, "text": "المتحدث عربي"}]
    result = translate_segments(rows, "ar", client=client)
    assert result[0]["text"] == "المتحدث عربي"
    assert client.calls == []


def test_translate_segments_reports_each_completed_segment_including_preserved_text():
    client = FakeClient()
    progress = []
    rows = [
        {"start": 0, "end": 1, "text": "مرحبا"},
        {"start": 1, "end": 2, "text": "Good morning"},
    ]
    translate_segments(
        rows, "ar", client=client,
        progress_callback=lambda *item: progress.append(item),
    )

    assert progress[0] == (1, 2, "1 / 2 segments")
    assert progress[-1] == (2, 2, "2 / 2 segments")


def test_malformed_batch_json_falls_back_to_source_text_per_segment():
    class MalformedBatchClient(FakeClient):
        def chat(self, model, messages, **kwargs):
            self.calls.append((model, messages, kwargs))
            return "not-json" if len(self.calls) == 1 else "{\"unexpected\": true}"

    client = MalformedBatchClient()
    result = translate_segments(
        [{"start": 0, "end": 1, "text": "Keep this source"}], "ar", client=client
    )
    assert result[0]["text"] == "Keep this source"
    assert result[0]["translated_text"] == "Keep this source"
    assert len(client.calls) == 2


def test_malformed_single_item_json_falls_back_to_source_text():
    class MalformedSingleClient(FakeClient):
        def chat(self, model, messages, **kwargs):
            self.calls.append((model, messages, kwargs))
            return "{\"translations\": [" if len(self.calls) == 2 else "{\"bad\": true}"

    client = MalformedSingleClient()
    result = translate_segments(
        [{"start": 0, "end": 1, "text": "Single source"}], "ar", client=client
    )
    assert result[0]["text"] == "Single source"
    assert result[0]["translated_text"] == "Single source"


def test_empty_single_item_response_falls_back_to_source_text():
    class EmptySingleClient(FakeClient):
        def chat(self, model, messages, **kwargs):
            self.calls.append((model, messages, kwargs))
            return "" if len(self.calls) == 2 else "{\"translations\": []}"

    client = EmptySingleClient()
    result = translate_segments(
        [{"start": 0, "end": 1, "text": "Empty response source"}], "ar", client=client
    )
    assert result[0]["text"] == "Empty response source"
    assert result[0]["translated_text"] == "Empty response source"


def test_translation_checkpoint_resumes_after_mid_batch_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(translation_module, "TRANSLATION_BATCH_SIZE", 1)
    checkpoint = tmp_path / "translation.json"
    rows = [
        {"start": 0, "end": 1, "text": "First"},
        {"start": 1, "end": 2, "text": "Second"},
        {"start": 2, "end": 3, "text": "Third"},
    ]

    class CrashClient:
        def __init__(self, crash_on_call=None):
            self.calls = []
            self.crash_on_call = crash_on_call

        def list_models(self):
            return [{"name": "qwen2.5:3b"}]

        def chat(self, model, messages, **kwargs):
            self.calls.append(messages[1]["content"])
            if self.crash_on_call == len(self.calls):
                raise RuntimeError("simulated translation crash")
            text = messages[1]["content"].split(". ", 1)[1]
            return json.dumps({"translations": [f"{text} translated"]})

    first = CrashClient(crash_on_call=2)
    try:
        translate_segments(rows, "ar", client=first, checkpoint_path=checkpoint)
    except RuntimeError as exc:
        assert str(exc) == "simulated translation crash"
    else:
        raise AssertionError("the fake translator should crash on segment 2")
    saved = json.loads(checkpoint.read_text(encoding="utf-8"))
    assert list(saved["segments"]) == ["0"]

    second = CrashClient()
    resumed = translate_segments(rows, "ar", client=second, checkpoint_path=checkpoint)
    assert second.calls == ["1. Second", "1. Third"]
    assert [row["translated_text"] for row in resumed] == [
        "First translated", "Second translated", "Third translated"
    ]


def test_select_voice_matches_arabic_and_english_locale_metadata():
    class Voice:
        def __init__(self, name, languages):
            self.name = name
            self.id = name.lower()
            self.languages = languages

    arabic = Voice("Microsoft Arabic", [b"\x05ar-SA"])
    english = Voice("Microsoft David", [b"\x05en-US"])
    assert select_voice([english, arabic], "ar") is arabic
    assert select_voice([arabic, english], "en") is english
    assert select_voice([english], "ar") is None


def test_translation_checks_ollama_reachability_before_chat_with_arabic_fix():
    class UnreachableClient(FakeClient):
        def list_models(self):
            raise RuntimeError("connection refused")

    client = UnreachableClient()
    try:
        translate_segments([{"start": 0, "end": 1, "text": "Hello"}], "ar", client=client)
    except RuntimeError as exc:
        assert "Ollama" in str(exc) and "شغّله" in str(exc)
    else:
        raise AssertionError("expected actionable Ollama error")
    assert client.calls == []


def test_translation_checks_selected_model_exists_before_chat():
    class MissingModelClient(FakeClient):
        def list_models(self):
            return [{"name": "llama3:8b"}]

    client = MissingModelClient()
    try:
        translate_segments([{"start": 0, "end": 1, "text": "Hello"}], "ar", client=client)
    except RuntimeError as exc:
        assert "qwen2.5:3b" in str(exc) and "نزّل" in str(exc)
    else:
        raise AssertionError("expected missing-model error")
    assert client.calls == []
