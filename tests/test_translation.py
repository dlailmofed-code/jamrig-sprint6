import json

from engine.dubbing import select_voice
from engine.translation import prepare_caption_rows, translate_segments


class FakeClient:
    def __init__(self):
        self.calls = []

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
