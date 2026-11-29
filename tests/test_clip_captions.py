from pathlib import Path

from engine.transcribe import write_clip_srt, write_kept_srt, write_overlay_srt


def test_clip_srt_is_retimed_to_clip_start_and_keeps_spoken_words(tmp_path: Path):
    result = write_clip_srt(
        [
            {"start": 0, "end": 3, "text": "قبل المقطع"},
            {"start": 4, "end": 6, "text": "هذا هو الصوت"},
            {"start": 8.2, "end": 9, "text": "بعد المقطع"},
        ],
        5,
        8,
        tmp_path / "clip.srt",
    )
    content = result.read_text(encoding="utf-8")
    assert "هذا هو الصوت" in content
    assert "00:00:00,000 --> 00:00:01,000" in content
    assert "قبل المقطع" not in content
    assert "بعد المقطع" not in content


def test_overlay_srt_is_short_and_empty_text_produces_no_burned_caption(tmp_path: Path):
    target = write_overlay_srt("كرت شاشة", 12, tmp_path / "overlay.srt")
    assert "كرت شاشة" in target.read_text(encoding="utf-8")
    empty = write_overlay_srt("", 12, tmp_path / "empty.srt")
    assert empty.read_text(encoding="utf-8") == ""


def test_kept_srt_retimes_after_removed_silence_and_drops_removed_speech(tmp_path: Path):
    result = write_kept_srt(
        [
            {"start": 1, "end": 2, "text": "First kept line"},
            {"start": 4, "end": 6, "text": "Removed silence line"},
            {"start": 8, "end": 9, "text": "Second kept line"},
        ],
        [(0, 3), (7, 10)],
        tmp_path / "clean.srt",
    )
    content = result.read_text(encoding="utf-8")
    assert "First kept line" in content
    assert "Second kept line" in content
    assert "Removed silence line" not in content
    assert "00:00:04,000 --> 00:00:05,000" in content
