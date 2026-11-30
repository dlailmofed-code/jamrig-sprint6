from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.typography import (
    SubtitleCue,
    apply_caption_reviews,
    build_subtitle_cues,
    caption_review_blockers,
    normalize_caption_text,
    review_subtitle_cue,
    wrap_caption_text,
    write_caption_review,
)


def test_normalization_preserves_arabic_joining_marks_and_bidi_controls():
    text = "\ufeffالسَّلام\u200d عليكم\u200f\r\nبخير\tاليوم"
    normalized = normalize_caption_text(text)
    assert "\u200d" in normalized
    assert "\u200f" in normalized
    assert "\ufeff" not in normalized
    assert normalized.splitlines() == ["السَّلام\u200d عليكم\u200f", "بخير اليوم"]
    assert normalize_caption_text(normalized) == normalized


def test_wrapping_uses_word_boundaries_and_keeps_all_text():
    text = "هذه جملة عربية طويلة للاختبار ولا ينبغي حذف أي كلمة"
    wrapped = wrap_caption_text(text, max_words_per_line=4)
    assert wrapped.splitlines() == ["هذه جملة عربية طويلة", "للاختبار ولا ينبغي حذف", "أي كلمة"]
    assert " ".join(wrapped.splitlines()) == text


def test_translation_cue_is_pending_and_has_stable_id_and_rtl_direction():
    source = [{"start": 1.0, "end": 2.0, "text": "Good morning"}]
    displayed = [{
        "start": 1.0, "end": 2.0, "text": "صباح الخير", "source_text": "Good morning",
        "translated_text": "صباح الخير", "translation_review_status": "needs_review",
        "translation_confidence": None,
    }]
    cue = build_subtitle_cues(source, displayed, target_language="ar")[0]
    assert cue.id == build_subtitle_cues(source, displayed, target_language="ar")[0].id
    assert cue.direction == "rtl"
    assert cue.translation == "صباح الخير"
    assert cue.review_status == "needs_review"
    assert caption_review_blockers([cue]) == [cue.id]


def test_human_review_approves_translation_and_removes_render_blocker(tmp_path):
    source = [{"start": 1.0, "end": 2.0, "text": "Hello there"}]
    displayed = [{
        "start": 1.0, "end": 2.0, "text": "مرحبا", "source_text": "Hello there",
        "translated_text": "مرحبا", "translation_review_status": "needs_review",
        "review_flags": ["machine_translation_requires_human_review"],
    }]
    cues = build_subtitle_cues(source, displayed, target_language="ar")
    target = write_caption_review(cues, tmp_path / "caption_review.json")
    records = json.loads(target.read_text(encoding="utf-8"))
    records[0]["review_status"] = "approved"
    records[0]["reviewed_by"] = "reviewer"
    records[0]["review_note"] = "Terminology checked"
    target.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    reviewed = apply_caption_reviews(cues, target)
    assert reviewed[0].reviewed_by == "reviewer"
    assert caption_review_blockers(reviewed) == []


def test_review_rejects_stale_source_timing_and_missing_reviewer(tmp_path):
    cue = build_subtitle_cues(
        [{"start": 0, "end": 1, "text": "Hello"}],
        [{"start": 0, "end": 1, "text": "مرحبًا", "source_text": "Hello", "translated_text": "مرحبًا", "translation_review_status": "needs_review"}],
    )[0]
    path = write_caption_review([cue], tmp_path / "review.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload[0]["source"] = "Changed source"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="stale"):
        apply_caption_reviews([cue], path)

    payload[0]["source"] = cue.source
    payload[0]["review_status"] = "approved"
    payload[0]["reviewed_by"] = None
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="reviewed_by"):
        apply_caption_reviews([cue], path)


def test_invalid_caption_timing_and_lines_are_rejected():
    with pytest.raises(ValueError, match="timing"):
        SubtitleCue("x", 2, 1, "source", None, "display", "en", None, "ltr", "Arial", 2, "bottom_safe", "not_required").validate()
    with pytest.raises(ValueError, match="max_words"):
        wrap_caption_text("hello", max_words_per_line=0)
