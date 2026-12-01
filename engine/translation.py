from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from core.checkpoints import CheckpointStore, atomic_write_json
from core.processes import CancellationRequested
from core.progress import UnitProgressCallback
from engine.local_models import DEFAULT_OLLAMA_URL, OllamaLocalClient
from engine.typography import normalize_caption_text, wrap_caption_text

DEFAULT_TRANSLATION_MODEL = "qwen2.5:3b"
TRANSLATION_BATCH_SIZE = 8


def detect_script(text: str) -> str:
    """Return ar/en based on the dominant alphabetic script in a transcript segment."""
    arabic = sum("\u0600" <= char <= "\u06ff" for char in text)
    latin = sum(char.isascii() and char.isalpha() for char in text)
    if arabic and arabic >= latin:
        return "ar"
    return "en"


def translate_segments(
    transcript: list[dict[str, Any]],
    target_language: str,
    *,
    model: str = DEFAULT_TRANSLATION_MODEL,
    client: OllamaLocalClient | None = None,
    progress_callback: UnitProgressCallback | None = None,
    checkpoint_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Translate caption segments through Ollama on localhost, preserving timing and metadata."""
    target = target_language.lower()
    if target not in {"ar", "en"}:
        raise ValueError("Translation target must be 'ar' or 'en'.")
    client = client or OllamaLocalClient(DEFAULT_OLLAMA_URL, timeout=1200.0)
    result = [dict(row) for row in transcript]
    for row in result:
        source_text = normalize_caption_text(row.get("source_text", row.get("text", "")))
        row["source_text"] = source_text
        row["source_language"] = row.get("source_language") or detect_script(source_text)
        row["target_language"] = target
        row["translated_text"] = None
        row["translation_confidence"] = None
        row["translation_review_status"] = "not_required"
        row["review_flags"] = list(row.get("review_flags", [])) if isinstance(row.get("review_flags", []), list) else []
    total_segments = len(result)
    completed_segments = 0
    checkpoint = _load_translation_checkpoint(checkpoint_path, transcript, target, model)
    if checkpoint is not None:
        for raw_index, saved in checkpoint.get("segments", {}).items():
            index = int(raw_index)
            if 0 <= index < len(result) and isinstance(saved, dict):
                result[index].update(saved)
                if result[index].get("translated_text") is not None:
                    completed_segments += 1

    def save_segment(index: int) -> None:
        if checkpoint_path is None:
            return
        current = _load_translation_checkpoint(checkpoint_path, transcript, target, model) or {
            "schema_version": 1,
            "input_hash": CheckpointStore.hash_settings(transcript),
            "settings_hash": CheckpointStore.hash_settings({"target": target, "model": model}),
            "segments": {},
        }
        current.setdefault("segments", {})[str(index)] = dict(result[index])
        atomic_write_json(checkpoint_path, current)

    valid = [(index, str(row.get("text", "")).strip()) for index, row in enumerate(result)]
    # Preserve speech already in the requested script instead of asking the model to paraphrase it.
    valid = [(index, text) for index, text in valid if text and detect_script(text) != target]
    valid = [(index, text) for index, text in valid if result[index].get("translated_text") is None]
    if valid:
        _validate_ollama_translation_model(client, model)
    if progress_callback is not None:
        for index, row in enumerate(result):
            text = str(row.get("text", "")).strip()
            if not text or detect_script(text) == target or row.get("translated_text") is not None:
                completed_segments += 1
                progress_callback(completed_segments, total_segments, f"{completed_segments} / {total_segments} segments")
                save_segment(index)
    schema = {
        "type": "object",
        "properties": {"translations": {"type": "array", "items": {"type": "string"}}},
        "required": ["translations"],
        "additionalProperties": False,
    }
    for offset in range(0, len(valid), TRANSLATION_BATCH_SIZE):
        batch = valid[offset:offset + TRANSLATION_BATCH_SIZE]
        numbered = "\n".join(f"{number}. {text}" for number, (_index, text) in enumerate(batch, 1))
        language_name = "Arabic" if target == "ar" else "English"
        raw = client.chat(
            model,
            [
                {
                    "role": "system",
                    "content": (
                        f"Translate each numbered spoken-video transcript segment into {language_name}. "
                        "Preserve meaning, names, numbers, and tone. If a segment is already in the target language, "
                        "keep it natural and faithful. Do not add facts, explanations, labels, or quotation marks. "
                        "Return exactly one translated string per input, in the same order."
                    ),
                },
                {"role": "user", "content": numbered},
            ],
            json_schema=schema,
            temperature=0.0,
            context_tokens=4096,
            keep_alive="10m",
            timeout=1200.0,
        )
        try:
            payload = json.loads(raw)
            translated = payload["translations"]
        except (json.JSONDecodeError, KeyError, TypeError):
            translated = None
        if not isinstance(translated, list) or len(translated) != len(batch):
            translated = []
            for _idx, _txt in batch:
                _raw = client.chat(
                    model,
                    [
                        {"role": "system", "content": f"Translate the user text into {language_name}. Preserve meaning, names, numbers and tone. Return JSON with one translated string only."},
                        {"role": "user", "content": "1. " + _txt},
                    ],
                    json_schema=schema, temperature=0.0, context_tokens=4096, keep_alive="10m", timeout=1200.0,
                )
                try:
                    _one = json.loads(_raw)["translations"]
                except (json.JSONDecodeError, KeyError, TypeError):
                    _one = None
                if not isinstance(_one, list) or not _one:
                    translated.append(_txt)
                else:
                    translated.append(_one[0] if len(_one) == 1 else " ".join(str(x) for x in _one))
        for (index, _source), text in zip(batch, translated):
            if not isinstance(text, str) or not text.strip():
                text = _source
            clean_translation = normalize_caption_text(text)
            result[index]["text"] = clean_translation
            result[index]["translated_text"] = clean_translation
            result[index]["translation_review_status"] = "needs_review"
            result[index]["review_flags"].append("machine_translation_requires_human_review")
            completed_segments += 1
            save_segment(index)
            if progress_callback is not None:
                progress_callback(completed_segments, total_segments, f"{completed_segments} / {total_segments} segments")
    return result



def _validate_ollama_translation_model(client: OllamaLocalClient, model: str) -> None:
    """Fail before translation with a user-actionable Arabic Ollama diagnostic."""
    try:
        installed = client.list_models()
    except CancellationRequested:
        raise
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeError(
            "تعذر الاتصال بـ Ollama للترجمة. ثبّت Ollama وشغّله من قائمة ابدأ، "
            "ثم أعد المحاولة. التفاصيل: " + str(exc)
        ) from exc
    requested = model.strip().casefold()
    names = {
        str(item.get("name", item.get("model", ""))).strip().casefold()
        for item in installed if isinstance(item, dict)
    }
    if requested not in names:
        raise RuntimeError(
            f"نموذج الترجمة المحلي «{model}» غير مثبت في Ollama. افتح إدارة النماذج في JAMRIG "
            f"ونزّل {model}، أو اختر نموذجًا مثبتًا ثم أعد المحاولة."
        )

def _load_translation_checkpoint(
    path: str | Path | None, transcript: list[dict[str, Any]], target: str, model: str,
) -> dict[str, Any] | None:
    if path is None:
        return None
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if (
            payload.get("schema_version") == 1
            and payload.get("input_hash") == CheckpointStore.hash_settings(transcript)
            and payload.get("settings_hash") == CheckpointStore.hash_settings({"target": target, "model": model})
            and isinstance(payload.get("segments"), dict)
        ):
            return payload
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        pass
    return None


def prepare_caption_rows(
    transcript: list[dict[str, Any]],
    caption_language: str,
    *,
    model: str = DEFAULT_TRANSLATION_MODEL,
    client: OllamaLocalClient | None = None,
    progress_callback: UnitProgressCallback | None = None,
    checkpoint_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Select original, Arabic, English, or source-plus-opposite-language caption text."""
    mode = caption_language.lower()
    if mode == "source":
        return [dict(row) for row in transcript]
    if mode in {"ar", "en"}:
        result = translate_segments(
            transcript, mode, model=model, client=client,
            progress_callback=progress_callback,
            checkpoint_path=checkpoint_path,
        )
        for row in result:
            row["display_text"] = row.get("text", "")
        return result
    if mode != "bilingual":
        raise ValueError("Caption language must be source, ar, en, or bilingual.")

    targets: dict[str, list[int]] = defaultdict(list)
    for index, row in enumerate(transcript):
        source_language = detect_script(str(row.get("text", "")))
        targets["en" if source_language == "ar" else "ar"].append(index)

    translated_by_index: dict[int, str] = {}
    for target, indices in targets.items():
        selected = [transcript[index] for index in indices]
        target_checkpoint = None
        if checkpoint_path is not None:
            checkpoint = Path(checkpoint_path)
            target_checkpoint = checkpoint.with_name(f"{checkpoint.stem}_{target}{checkpoint.suffix}")
        translated = translate_segments(
            selected, target, model=model, client=client,
            progress_callback=progress_callback,
            checkpoint_path=target_checkpoint,
        )
        translated_by_index.update({index: row["text"] for index, row in zip(indices, translated)})

    result = []
    for index, original in enumerate(transcript):
        row = dict(original)
        original_text = str(original.get("text", "")).strip()
        translated_text = translated_by_index.get(index, "").strip()
        if detect_script(original_text) == "ar":
            row["text"] = f"{original_text}\n{translated_text}" if translated_text else original_text
        else:
            row["text"] = f"{translated_text}\n{original_text}" if translated_text else original_text
        row["source_text"] = original_text
        row["translated_text"] = translated_text or None
        row["target_language"] = "en" if detect_script(original_text) == "ar" else "ar"
        row["translation_review_status"] = "needs_review" if translated_text else "not_required"
        row["translation_confidence"] = None
        if translated_text:
            flags = list(row.get("review_flags", [])) if isinstance(row.get("review_flags", []), list) else []
            if "machine_translation_requires_human_review" not in flags:
                flags.append("machine_translation_requires_human_review")
            row["review_flags"] = flags
        row["display_text"] = row["text"]
        result.append(row)
    return result


def write_transcript_srt(transcript: list[dict[str, Any]], path: str | Path) -> Path:
    """Write caption rows (source or translated) as a standard UTF-8 SubRip file."""
    from engine.transcribe import _timestamp

    lines: list[str] = []
    number = 0
    for row in transcript:
        if not isinstance(row, dict):
            continue
        try:
            start, end = float(row.get("start", 0)), float(row.get("end", 0))
        except (TypeError, ValueError):
            continue
        text = wrap_caption_text(row.get("text", ""))
        if not text or end <= start:
            continue
        number += 1
        lines.extend([str(number), f"{_timestamp(start)} --> {_timestamp(end)}", text, ""])
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    return target
