from __future__ import annotations

import math
import random
import re
import shutil
import struct
import subprocess
import unicodedata
import wave
from pathlib import Path
from typing import Any, Iterable


CENSOR_SOUNDS = ("none", "duck", "beep", "mute")
DEFAULT_CENSOR_TERMS = (
    "فك", "فاك", "fuck", "f*ck", "fucking", "fucked", "fuckin", "fck",
    "shit", "sh*t", "bullshit", "bitch", "bastard", "asshole", "motherfucker", "damn",
    "يا كلب", "ياكلب", "ابن الكلب", "يا حمار",
)

_TOKEN_RE = re.compile(r"[a-z0-9]+|[\u0600-\u06ff]+", re.IGNORECASE)
_DIACRITICS_RE = re.compile(r"[\u064b-\u065f\u0670\u0640]")
_JOINED_SPELLING_RE = re.compile(r"(?<=[a-z0-9\u0600-\u06ff])[*#$@._-]+(?=[a-z0-9\u0600-\u06ff])", re.IGNORECASE)
_MAX_PHRASE_GAP_SECONDS = 0.9


def _tokens(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", str(text)).casefold()
    normalized = _DIACRITICS_RE.sub("", normalized)
    normalized = _JOINED_SPELLING_RE.sub("", normalized)
    normalized = normalized.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي"}))
    tokens = _TOKEN_RE.findall(normalized)
    return ["fuck" if token == "fck" else token for token in tokens]


def _normalized_terms(terms: Iterable[str] | None) -> list[tuple[str, ...]]:
    source = DEFAULT_CENSOR_TERMS if terms is None else terms
    unique: list[tuple[str, ...]] = []
    seen: set[tuple[str, ...]] = set()
    for term in source:
        tokens = tuple(_tokens(str(term).strip()))
        if tokens and tokens not in seen:
            seen.add(tokens)
            unique.append(tokens)
    return unique


def find_censor_ranges(
    transcript: list[dict[str, Any]],
    terms: Iterable[str] | None = None,
    *,
    padding: float = 0.05,
) -> list[tuple[float, float]]:
    """Find matching words/phrases using Whisper word timings, with segment-time fallback."""
    banned = _normalized_terms(terms)
    if not banned:
        return []

    timed_tokens: list[tuple[str, float, float]] = []
    for row in transcript:
        if not isinstance(row, dict):
            continue
        try:
            row_start = max(0.0, float(row.get("start", 0)))
            row_end = float(row.get("end", 0))
        except (TypeError, ValueError):
            continue
        if row_end <= row_start:
            continue

        usable_words = []
        for word in row.get("words", []) or []:
            if not isinstance(word, dict):
                continue
            try:
                start = max(0.0, float(word.get("start", row_start)))
                end = float(word.get("end", start))
            except (TypeError, ValueError):
                continue
            word_tokens = _tokens(str(word.get("word", "")))
            if end > start and word_tokens:
                usable_words.extend((token, start, end) for token in word_tokens)

        if usable_words:
            timed_tokens.extend(usable_words)
        else:
            text_tokens = _tokens(str(row.get("text", "")))
            timed_tokens.extend((token, row_start, row_end) for token in text_tokens)

    timed_tokens.sort(key=lambda item: (item[1], item[2]))
    raw_matches: list[tuple[float, float]] = []
    token_values = [item[0] for item in timed_tokens]
    for phrase in banned:
        width = len(phrase)
        for index in range(0, len(token_values) - width + 1):
            if tuple(token_values[index:index + width]) == phrase:
                phrase_words = timed_tokens[index:index + width]
                if any(
                    phrase_words[offset][1] - phrase_words[offset - 1][2] > _MAX_PHRASE_GAP_SECONDS
                    for offset in range(1, width)
                ):
                    continue
                raw_matches.append((timed_tokens[index][1], timed_tokens[index + width - 1][2]))

    if not raw_matches:
        return []
    padded = sorted(
        (max(0.0, start - max(0.0, padding)), max(start + 0.03, end + max(0.0, padding)))
        for start, end in raw_matches
    )
    merged: list[list[float]] = []
    for start, end in padded:
        if merged and start <= merged[-1][1] + 0.03:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def synthesize_censor_sound(kind: str, output_path: str | Path, *, sample_rate: int = 44100) -> Path:
    """Generate a short, original duck-like quack or censor beep without external assets."""
    if kind not in {"duck", "beep"}:
        raise ValueError("Only 'duck' and 'beep' sounds can be synthesized.")
    duration = 0.42 if kind == "duck" else 0.34
    samples = int(sample_rate * duration)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(41)
    phase = 0.0
    frames = bytearray()
    for index in range(samples):
        t = index / sample_rate
        progress = t / duration
        attack = min(1.0, t / 0.018)
        release = min(1.0, max(0.0, (duration - t) / 0.045))
        if kind == "beep":
            signal = math.sin(2.0 * math.pi * 960.0 * t)
            envelope = attack * release
        else:
            fundamental = 470.0 - 185.0 * progress + 18.0 * math.sin(2.0 * math.pi * 7.0 * t)
            phase += 2.0 * math.pi * fundamental / sample_rate
            raw = math.sin(phase) + 0.48 * math.sin(2.0 * phase) + 0.2 * math.sin(3.0 * phase)
            signal = math.tanh(2.4 * raw) + 0.07 * rng.uniform(-1.0, 1.0)
            envelope = attack * release * math.exp(-1.8 * progress)
        value = max(-1.0, min(1.0, signal * envelope * 0.72))
        frames.extend(struct.pack("<h", int(value * 32767)))
    with wave.open(str(output), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(frames)
    return output


def render_censored_source(
    input_path: str | Path,
    output_path: str | Path,
    ranges: list[tuple[float, float]],
    duration: float,
    sound: str,
) -> Path:
    """Cover detected spans in a new video; never edits the user's source file."""
    if sound not in CENSOR_SOUNDS:
        raise ValueError(f"Unsupported censor sound: {sound}")
    source = Path(input_path).resolve()
    output = Path(output_path).resolve()
    if sound == "none" or not ranges:
        return source
    if source == output:
        raise ValueError("Censored output must be a new file; the source video is never overwritten.")
    bounded = sorted(
        (max(0.0, float(start)), min(float(duration), float(end)))
        for start, end in ranges
        if float(end) > float(start) and float(start) < float(duration) and float(end) > 0
    )
    if not bounded:
        return source
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found on PATH")
    output.parent.mkdir(parents=True, exist_ok=True)

    intervals: list[list[float]] = []
    for start, end in bounded:
        if end <= start:
            continue
        if intervals and start <= intervals[-1][1] + 0.01:
            intervals[-1][1] = max(intervals[-1][1], end)
        else:
            intervals.append([start, end])
    if not intervals:
        return source

    enabled = "+".join(
        f"between(t\\,{start:.3f}\\,{end:.3f})" for start, end in intervals
    )
    graph = [f"[0:a]volume=0:enable='{enabled}'[base]"]
    command = [ffmpeg, "-y", "-hide_banner", "-i", str(source)]
    sound_labels: list[str] = []

    sound_path: Path | None = None
    if sound in {"duck", "beep"}:
        sound_path = synthesize_censor_sound(sound, output.with_name(f".{output.stem}_{sound}.wav"))
        for index, (start, end) in enumerate(intervals, start=1):
            command.extend(["-stream_loop", "-1", "-i", str(sound_path)])
            span = max(0.03, end - start)
            fade_in = min(0.01, span / 4)
            fade_out = min(0.02, span / 3)
            fade_out_start = max(0.0, span - fade_out)
            delay = max(0, int(round(start * 1000)))
            label = f"censor{index}"
            graph.append(
                f"[{index}:a]atrim=duration={span:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fade_in:.3f},"
                f"afade=t=out:st={fade_out_start:.3f}:d={fade_out:.3f},"
                f"volume=0.82,adelay={delay}|{delay}[{label}]"
            )
            sound_labels.append(f"[{label}]")
        inputs = "".join(sound_labels)
        graph.append(
            f"[base]{inputs}amix=inputs={len(sound_labels) + 1}:duration=first:normalize=0,"
            "alimiter=limit=0.95[aout]"
        )
    else:
        graph.append("[base]anull[aout]")

    command.extend([
        "-filter_complex", ";".join(graph),
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{max(0.1, float(duration)):.3f}", "-movflags", "+faststart", str(output),
    ])
    try:
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr[-4000:])
    finally:
        if sound_path and sound_path.exists():
            sound_path.unlink()
    return output
