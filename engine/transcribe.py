from __future__ import annotations

import gc
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

from core.checkpoints import CheckpointStore, atomic_write_json
from core.progress import UnitProgressCallback
from engine.typography import normalize_caption_text, wrap_caption_text


def transcribe_to_srt(
    input_path: str | Path,
    output_dir: str | Path,
    model_name: str = "large-v3-turbo",
    language: str | None = "auto",
    device: str = "cuda",
    compute_type: str = "int8_float16",
    progress_callback: UnitProgressCallback | None = None,
    checkpoint_path: str | Path | None = None,
    chunk_seconds: float = 600.0,
    overlap_seconds: float = 1.0,
) -> tuple[Path, Path]:
    """Transcribe in the detected spoken language; keep mixed-language wording unchanged."""
    model_reference: str | Path = model_name
    if model_name == "large-v3-turbo":
        from engine.first_run import has_whisper_weights, whisper_model_path

        local_model = whisper_model_path()
        if has_whisper_weights(local_model):
            model_reference = local_model
        elif os.name == "nt" and getattr(sys, "frozen", False):
            raise RuntimeError(
                f"Required Whisper weights are missing or incomplete at {local_model}. "
                "Restart JAMRIG setup before transcribing."
            )
    if isinstance(model_reference, Path) and model_reference.is_dir():
        _pre = model_reference / "preprocessor_config.json"
        if not _pre.exists():
            _pre.write_text('{"chunk_length": 30, "feature_extractor_type": "WhisperFeatureExtractor", "feature_size": 128, "hop_length": 160, "n_fft": 400, "n_samples": 480000, "nb_max_frames": 3000, "padding_side": "right", "padding_value": 0.0, "processor_class": "WhisperProcessor", "return_attention_mask": false, "sampling_rate": 16000}', encoding="utf-8")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Optional dependency missing: install faster-whisper to enable transcription") from exc
    used_device = device
    used_compute_type = compute_type
    fallback_reason = None
    try:
        model = WhisperModel(str(model_reference), device=device, compute_type=compute_type)
    except Exception as exc:
        if not device.lower().startswith("cuda"):
            raise RuntimeError(f"Could not initialize faster-whisper on {device}: {exc}") from exc
        fallback_reason = f"{type(exc).__name__}: {exc}"[:500]
        try:
            model = WhisperModel(str(model_reference), device="cpu", compute_type="int8")
        except Exception as cpu_exc:
            raise RuntimeError(
                f"CUDA initialization failed ({fallback_reason}); CPU fallback also failed: {cpu_exc}"
            ) from cpu_exc
        used_device = "cpu"
        used_compute_type = "int8"
    detected_language = None if language in {None, "", "auto"} else language
    if used_device.lower().startswith("cuda"):
        try:
            import numpy as _np
            _probe_segments, _probe_info = model.transcribe(
                _np.zeros(16000, dtype=_np.float32), language="en", vad_filter=False
            )
            list(_probe_segments)
        except Exception as probe_exc:
            fallback_reason = f"{type(probe_exc).__name__}: {probe_exc}"[:500]
            del model
            model = WhisperModel(str(model_reference), device="cpu", compute_type="int8")
            used_device = "cpu"
            used_compute_type = "int8"
    if checkpoint_path is not None:
        rows, info = _transcribe_chunked(
            model, input_path, checkpoint_path, detected_language,
            chunk_seconds=chunk_seconds, overlap_seconds=overlap_seconds,
            model_name=model_name, progress_callback=progress_callback,
        )
    else:
        segments, info = model.transcribe(
            str(input_path), language=detected_language, word_timestamps=True, vad_filter=True
        )
        rows = []
        for segment in segments:
            text = normalize_caption_text(segment.text)
            if not text:
                continue
            rows.append(_segment_row(segment, text))
            if progress_callback is not None:
                duration = getattr(info, "duration", None)
                known_duration = duration is not None and float(duration) > 0
                progress_callback(
                    float(segment.end),
                    float(duration) if known_duration else None,
                    f"{float(segment.end):.1f} / {float(duration):.1f} audio seconds"
                    if known_duration else "audio duration unavailable",
                )
    srt_lines = []
    for row in rows:
        srt_lines += [str(len(srt_lines) // 4 + 1), f"{_timestamp(row['start'])} --> {_timestamp(row['end'])}", row["text"], ""]
    del model
    gc.collect()
    out = Path(output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(input_path).stem
    srt = out / f"{stem}.captions.srt"
    js = out / f"{stem}.transcript.json"
    srt.write_text("\n".join(srt_lines), encoding="utf-8")
    transcript_data = {
        "schema_version": 1,
        "language": getattr(info, "language", None) or "unknown",
        "language_probability": getattr(info, "language_probability", None),
        "duration": info.duration,
        "device": used_device,
        "compute_type": used_compute_type,
        "fallback_reason": fallback_reason,
        "segments": rows,
    }
    js.write_text(json.dumps(transcript_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return srt, js


def _segment_row(segment, text: str) -> dict:
    return {
        "start": float(segment.start),
        "end": float(segment.end),
        "text": text,
        "words": [
            {"start": w.start, "end": w.end, "word": w.word}
            for w in (segment.words or [])
        ],
    }


def _probe_audio_duration(input_path: str | Path) -> float:
    try:
        import av
        with av.open(str(input_path)) as container:
            if container.duration is not None:
                return float(container.duration / av.time_base)
            stream = next((item for item in container.streams if item.type == "audio"), None)
            if stream and stream.duration is not None and stream.time_base is not None:
                return float(stream.duration * stream.time_base)
    except Exception as exc:
        raise RuntimeError(f"Could not determine audio duration for resumable transcription: {exc}") from exc
    raise RuntimeError("Could not determine audio duration for resumable transcription")


def _transcribe_chunked(
    model, input_path: str | Path, checkpoint_path: str | Path, language: str | None,
    *, chunk_seconds: float, overlap_seconds: float, model_name: str,
    progress_callback: UnitProgressCallback | None,
):
    if chunk_seconds <= 0 or overlap_seconds < 0 or overlap_seconds >= chunk_seconds:
        raise ValueError("chunk_seconds must be positive and overlap_seconds must be smaller")
    duration = _probe_audio_duration(input_path)
    input_hash = CheckpointStore.hash_inputs([input_path])
    settings_hash = CheckpointStore.hash_settings({
        "model": model_name, "language": language, "chunk_seconds": chunk_seconds,
        "overlap_seconds": overlap_seconds,
    })
    payload = None
    try:
        candidate = json.loads(Path(checkpoint_path).read_text(encoding="utf-8"))
        if (
            candidate.get("schema_version") == 1
            and candidate.get("input_hash") == input_hash
            and candidate.get("settings_hash") == settings_hash
            and candidate.get("duration") == duration
        ):
            payload = candidate
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        payload = None
    if payload is None:
        payload = {"schema_version": 1, "input_hash": input_hash, "settings_hash": settings_hash,
                   "duration": duration, "chunks": []}
    completed = {int(item["index"]): item for item in payload.get("chunks", []) if isinstance(item, dict)}
    total_chunks = max(1, int((duration + chunk_seconds - 1e-9) // chunk_seconds))
    for index in range(total_chunks):
        start = index * chunk_seconds
        end = min(duration, start + chunk_seconds)
        if index not in completed:
            segments, _info = model.transcribe(
                str(input_path), language=language, word_timestamps=True,
                vad_filter=False, clip_timestamps=[start, end],
                condition_on_previous_text=False,
            )
            chunk_rows = []
            for segment in segments:
                text = normalize_caption_text(segment.text)
                if text and (index == 0 or float(segment.start) >= start + overlap_seconds):
                    chunk_rows.append(_segment_row(segment, text))
            item = {"index": index, "start": start, "end": end, "rows": chunk_rows}
            completed[index] = item
            payload["chunks"] = [completed[key] for key in sorted(completed)]
            atomic_write_json(checkpoint_path, payload)
        if progress_callback is not None:
            progress_callback(end, duration, f"{end:.1f} / {duration:.1f} audio seconds")
    rows = [row for index in sorted(completed) for row in completed[index].get("rows", [])]
    rows.sort(key=lambda row: (float(row["start"]), float(row["end"]), row["text"]))
    deduped = []
    seen = set()
    for row in rows:
        key = (row["start"], row["end"], row["text"])
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    return deduped, SimpleNamespace(language=language or "unknown", language_probability=None, duration=duration)


def write_clip_srt(transcript: list[dict], start: float, end: float, path: str | Path) -> Path:
    """Write source-language captions re-timed to one short output."""
    lines = []
    number = 0
    for row in transcript:
        if not isinstance(row, dict):
            continue
        try:
            row_start, row_end = float(row.get("start", 0)), float(row.get("end", 0))
        except (TypeError, ValueError):
            continue
        text = wrap_caption_text(row.get("text", ""))
        overlap_start, overlap_end = max(start, row_start), min(end, row_end)
        if not text or overlap_end <= overlap_start:
            continue
        number += 1
        lines.extend([
            str(number),
            f"{_timestamp(overlap_start - start)} --> {_timestamp(overlap_end - start)}",
            text,
            "",
        ])
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def write_kept_srt(transcript: list[dict], keep_ranges: list[tuple[float, float]], path: str | Path) -> Path:
    """Retiming subtitles to match a silence-trimmed render that concatenates kept ranges."""
    rows = []
    offset = 0.0
    for keep_start, keep_end in keep_ranges:
        for row in transcript:
            if not isinstance(row, dict):
                continue
            try:
                row_start, row_end = float(row.get("start", 0)), float(row.get("end", 0))
            except (TypeError, ValueError):
                continue
            text = wrap_caption_text(row.get("text", ""))
            clipped_start, clipped_end = max(row_start, keep_start), min(row_end, keep_end)
            if text and clipped_end > clipped_start:
                rows.append((
                    offset + clipped_start - keep_start,
                    offset + clipped_end - keep_start,
                    text,
                ))
        offset += max(0.0, keep_end - keep_start)
    lines = []
    for index, (start, end, text) in enumerate(sorted(rows), start=1):
        lines.extend([str(index), f"{_timestamp(start)} --> {_timestamp(end)}", text, ""])
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def write_overlay_srt(text: str, duration: float, path: str | Path) -> Path:
    """Create a brief, reviewable top-of-frame keyword card for a promo."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    clean = normalize_caption_text(text).replace("\n", " ")[:100]
    if clean and duration > 0:
        # Never extend an overlay beyond a short rendered clip.
        end = min(duration, 3.0)
        content = f"1\n{_timestamp(0)} --> {_timestamp(end)}\n{clean}\n" if end > 0 else ""
    else:
        content = ""
    target.write_text(content, encoding="utf-8")
    return target


def _timestamp(seconds: float) -> str:
    milliseconds = max(0, int(round(seconds * 1000)))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"
