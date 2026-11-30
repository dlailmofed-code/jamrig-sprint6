from __future__ import annotations

import hashlib
import json
import math
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


REVIEW_STATUSES = {"not_required", "needs_review", "approved", "rejected"}
CAPTION_POSITIONS = {"bottom_safe", "top_safe", "center"}


@dataclass
class SubtitleCue:
    id: str
    start: float
    end: float
    source: str
    translation: str | None
    display_text: str
    source_language: str
    target_language: str | None
    direction: str
    font: str
    max_lines: int
    position: str
    review_status: str
    confidence: float | None = None
    review_flags: list[str] | None = None
    reviewed_by: str | None = None
    review_note: str | None = None

    def validate(self) -> None:
        if not self.id.strip():
            raise ValueError("caption id must not be empty")
        if any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(float(item)) for item in (self.start, self.end)):
            raise ValueError("caption timing must be finite numbers")
        if self.start < 0 or self.end <= self.start:
            raise ValueError("caption timing must have end > start and start >= 0")
        if not self.source.strip() or not self.display_text.strip():
            raise ValueError("caption source and display_text must not be empty")
        if self.direction not in {"rtl", "ltr"}:
            raise ValueError("caption direction must be rtl or ltr")
        if self.review_status not in REVIEW_STATUSES:
            raise ValueError("caption review_status is invalid")
        if self.position not in CAPTION_POSITIONS:
            raise ValueError("caption position is invalid")
        if isinstance(self.max_lines, bool) or not isinstance(self.max_lines, int) or not 1 <= self.max_lines <= 4:
            raise ValueError("caption max_lines must be between 1 and 4")
        if self.confidence is not None and (isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not math.isfinite(float(self.confidence)) or not 0 <= float(self.confidence) <= 1):
            raise ValueError("caption confidence must be between 0 and 1")


def normalize_caption_text(text: Any) -> str:
    """Normalize Unicode without pre-shaping Arabic; libass must perform BiDi/shaping at render time."""
    value = unicodedata.normalize("NFC", str(text or "")).replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for line in value.split("\n"):
        joining_and_direction_marks = {"\u061c", "\u200c", "\u200d", "\u200e", "\u200f"}
        cleaned = "".join(
            char for char in line
            if unicodedata.category(char) not in {"Cc", "Cf"} or char == "\t" or char in joining_and_direction_marks
        )
        lines.append(" ".join(cleaned.replace("\t", " ").split()))
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def wrap_caption_text(text: Any, *, max_words_per_line: int = 7) -> str:
    """Wrap at word boundaries, retain all words and preserve explicit bilingual line breaks."""
    if isinstance(max_words_per_line, bool) or not isinstance(max_words_per_line, int) or not 1 <= max_words_per_line <= 20:
        raise ValueError("max_words_per_line must be between 1 and 20")
    normalized = normalize_caption_text(text)
    wrapped: list[str] = []
    for paragraph in normalized.split("\n"):
        words = paragraph.split()
        for offset in range(0, len(words), max_words_per_line):
            wrapped.append(" ".join(words[offset:offset + max_words_per_line]))
    return "\n".join(line for line in wrapped if line)


def _script(text: str) -> str:
    arabic = sum("\u0600" <= char <= "\u06ff" for char in text)
    latin = sum(char.isascii() and char.isalpha() for char in text)
    if arabic and latin:
        return "mixed"
    if arabic:
        return "ar"
    if latin:
        return "en"
    return "unknown"


def build_subtitle_cues(
    source_rows: list[dict[str, Any]], display_rows: list[dict[str, Any]] | None = None, *,
    source_language: str = "unknown", target_language: str | None = None,
    font: str = "Arial", max_lines: int = 2, position: str = "bottom_safe",
) -> list[SubtitleCue]:
    if display_rows is not None and len(display_rows) != len(source_rows):
        raise ValueError("source_rows and display_rows must have the same length")
    cues = []
    for index, source_row in enumerate(source_rows):
        row = display_rows[index] if display_rows is not None else source_row
        if not isinstance(source_row, dict) or not isinstance(row, dict):
            continue
        try:
            start, end = float(row.get("start", source_row.get("start"))), float(row.get("end", source_row.get("end")))
        except (TypeError, ValueError):
            continue
        original = normalize_caption_text(row.get("source_text", source_row.get("text", "")))
        translated = normalize_caption_text(row.get("translated_text", "")) or None
        display = wrap_caption_text(row.get("text", source_row.get("text", "")))
        if not original or not display or not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            continue
        direction = "rtl" if _script(display) in {"ar", "mixed"} else "ltr"
        status = str(row.get("translation_review_status", "not_required"))
        confidence = row.get("translation_confidence")
        flags = list(row.get("review_flags", [])) if isinstance(row.get("review_flags", []), list) else []
        cue = SubtitleCue(
            id=str(row.get("segment_id") or row.get("id") or "cap:" + hashlib.sha256(
                f"{start:.3f}:{end:.3f}:{original}".encode("utf-8")
            ).hexdigest()[:16]),
            start=start, end=end, source=original, translation=translated,
            display_text=display, source_language=str(row.get("source_language") or source_language),
            target_language=(row.get("target_language") or target_language) if translated else None, direction=direction,
            font=font, max_lines=max_lines, position=position, review_status=status,
            confidence=confidence, review_flags=flags,
        )
        cue.validate()
        cues.append(cue)
    return cues


def caption_review_blockers(cues: list[SubtitleCue], *, minimum_confidence: float = 0.65) -> list[str]:
    """Report translations that must not reach a final burn-in until reviewed."""
    if isinstance(minimum_confidence, bool) or not isinstance(minimum_confidence, (int, float)) or not 0 <= minimum_confidence <= 1:
        raise ValueError("minimum_confidence must be between 0 and 1")
    blockers = []
    for cue in cues:
        cue.validate()
        if cue.review_status == "rejected":
            blockers.append(cue.id)
        elif cue.translation and cue.review_status != "approved":
            blockers.append(cue.id)
        elif cue.translation and cue.confidence is not None and cue.confidence < minimum_confidence and cue.review_status != "approved":
            blockers.append(cue.id)
        elif cue.review_flags and cue.review_status not in {"approved", "not_required"}:
            blockers.append(cue.id)
    return list(dict.fromkeys(blockers))


def review_subtitle_cue(
    cue: SubtitleCue, *, approved: bool, reviewed_by: str,
    corrected_text: str | None = None, note: str | None = None,
) -> SubtitleCue:
    """Record a human decision; generated translations are never implicitly approved."""
    if not isinstance(approved, bool):
        raise ValueError("approved must be a boolean")
    reviewer = normalize_caption_text(reviewed_by)
    if not reviewer or len(reviewer) > 120:
        raise ValueError("reviewed_by must be non-empty text up to 120 characters")
    if corrected_text is not None:
        corrected = normalize_caption_text(corrected_text)
        if not corrected:
            raise ValueError("corrected_text must not be empty")
        cue.display_text = wrap_caption_text(corrected)
        cue.translation = corrected
    if approved and not cue.translation:
        raise ValueError("a translated cue needs translation text before approval")
    cue.review_status = "approved" if approved else "rejected"
    cue.reviewed_by = reviewer
    cue.review_note = normalize_caption_text(note) if note else None
    cue.validate()
    return cue


def write_caption_review(cues: list[SubtitleCue], path: str | Path) -> Path:
    for cue in cues:
        cue.validate()
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps([asdict(cue) for cue in cues], ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)
    return target


def apply_caption_reviews(cues: list[SubtitleCue], path: str | Path) -> list[SubtitleCue]:
    """Apply an edited review JSON only when IDs, source text, and timing still match."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read caption review file: {exc}") from exc
    if not isinstance(payload, list):
        raise ValueError("caption review file must contain a JSON array")
    indexed = {item.id: item for item in cues}
    seen: set[str] = set()
    for record in payload:
        if not isinstance(record, dict):
            raise ValueError("caption review entries must be objects")
        cue_id = record.get("id")
        if not isinstance(cue_id, str) or cue_id not in indexed:
            raise ValueError(f"caption review references an unknown or stale cue ID: {cue_id}")
        if cue_id in seen:
            raise ValueError(f"caption review contains duplicate cue ID: {cue_id}")
        seen.add(cue_id)
        cue = indexed[cue_id]
        if record.get("source") != cue.source or record.get("start") != cue.start or record.get("end") != cue.end:
            raise ValueError(f"caption review is stale for cue {cue_id}; source text or timing changed")
        status = record.get("review_status")
        if status not in {"approved", "rejected", "needs_review", "not_required"}:
            raise ValueError(f"invalid review_status for cue {cue_id}")
        reviewer = record.get("reviewed_by")
        if status in {"approved", "rejected"} and (not isinstance(reviewer, str) or not reviewer.strip()):
            raise ValueError(f"cue {cue_id} needs reviewed_by for an explicit decision")
        if status == "approved":
            translation = normalize_caption_text(record.get("translation"))
            display_text = normalize_caption_text(record.get("display_text"))
            if cue.translation and not translation:
                raise ValueError(f"approved translated cue {cue_id} must include translation text")
            if not display_text:
                raise ValueError(f"approved cue {cue_id} must include display_text")
            cue.translation = translation or None
            cue.display_text = wrap_caption_text(display_text)
        cue.review_status = status
        cue.reviewed_by = reviewer if isinstance(reviewer, str) else None
        cue.review_note = normalize_caption_text(record.get("review_note")) or None
        cue.validate()
    return cues
