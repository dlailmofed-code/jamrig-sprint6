from __future__ import annotations

import gc
import json
from pathlib import Path


def transcribe_to_srt(input_path: str | Path, output_dir: str | Path, model_name: str = "large-v3-turbo", language: str = "ar", device: str = "cuda", compute_type: str = "int8_float16") -> tuple[Path, Path]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Optional dependency missing: install faster-whisper to enable transcription") from exc
    used_device = device
    used_compute_type = compute_type
    fallback_reason = None
    try:
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
    except Exception as exc:
        if not device.lower().startswith("cuda"):
            raise RuntimeError(f"Could not initialize faster-whisper on {device}: {exc}") from exc
        fallback_reason = f"{type(exc).__name__}: {exc}"[:500]
        try:
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
        except Exception as cpu_exc:
            raise RuntimeError(
                f"CUDA initialization failed ({fallback_reason}); CPU fallback also failed: {cpu_exc}"
            ) from cpu_exc
        used_device = "cpu"
        used_compute_type = "int8"
    segments, info = model.transcribe(str(input_path), language=language, word_timestamps=True, vad_filter=True)
    rows = []
    srt_lines = []
    for index, segment in enumerate(segments, start=1):
        text = segment.text.strip()
        if not text:
            continue
        rows.append({"start": segment.start, "end": segment.end, "text": text, "words": [{"start": w.start, "end": w.end, "word": w.word} for w in (segment.words or [])]})
        srt_lines += [str(len(rows)), f"{_timestamp(segment.start)} --> {_timestamp(segment.end)}", text, ""]
    del segments, model
    gc.collect()
    out = Path(output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(input_path).stem
    srt = out / f"{stem}.ar.srt"
    js = out / f"{stem}.transcript.json"
    srt.write_text("\n".join(srt_lines), encoding="utf-8")
    transcript_data = {
        "language": info.language,
        "duration": info.duration,
        "device": used_device,
        "compute_type": used_compute_type,
        "fallback_reason": fallback_reason,
        "segments": rows,
    }
    js.write_text(json.dumps(transcript_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return srt, js


def _timestamp(seconds: float) -> str:
    milliseconds = int(round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"
