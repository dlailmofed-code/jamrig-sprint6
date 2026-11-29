from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class PromoCandidate:
    start: float
    end: float
    score: float
    hook: str
    reason: list[str]


def _text_score(text: str) -> float:
    if not text:
        return 0.2
    hooks = r"(لكن|المشكلة|الحل|النتيجة|مهم|سر|خطأ|أفضل|كيف|لماذا|سعر|مجاني|جديد|لازم|تابع|اشترك)"
    hits = len(re.findall(hooks, text, flags=re.I))
    length_bonus = 0.15 if 8 <= len(text.split()) <= 70 else 0.0
    return min(1.0, 0.25 + hits * 0.12 + length_bonus)


def rank_scene_candidates(scenes: list[dict], transcript: list[dict] | None = None, max_seconds: float = 45.0) -> list[PromoCandidate]:
    transcript = transcript or []
    candidates: list[PromoCandidate] = []
    for scene in scenes:
        start, end = float(scene["start"]), float(scene["end"])
        if end - start < 3.0:
            continue
        if end - start > max_seconds:
            end = start + max_seconds
        visual = scene.get("visual") or {}
        text = " ".join(x.get("text", "") for x in transcript if x.get("end", 0) >= start and x.get("start", 0) <= end)
        visual_score = float(visual.get("visual_hook", 0.25) or 0.25)
        energy = float(visual.get("energy", 0.25) or 0.25)
        score = min(1.0, 0.45 * _text_score(text) + 0.35 * visual_score + 0.20 * energy)
        reason = []
        if _text_score(text) >= 0.5: reason.append("strong_transcript_hook")
        if visual_score >= 0.5: reason.append("visual_hook")
        if energy >= 0.5: reason.append("high_visual_energy")
        hook = " ".join(text.split()[:10]) or str(visual.get("summary", "Best moment"))
        candidates.append(PromoCandidate(start, end, round(score, 4), hook, reason))
    return sorted(candidates, key=lambda item: item.score, reverse=True)


def choose_promos(candidates: list[PromoCandidate], count: int = 3, min_gap: float = 15.0) -> list[PromoCandidate]:
    selected: list[PromoCandidate] = []
    for candidate in candidates:
        if all(abs(candidate.start - item.start) >= min_gap for item in selected):
            selected.append(candidate)
        if len(selected) >= count:
            break
    return selected


def write_promo_plan(candidates: list[PromoCandidate], path: str | Path) -> Path:
    destination = Path(path)
    destination.write_text(json.dumps([asdict(x) for x in candidates], ensure_ascii=False, indent=2), encoding="utf-8")
    return destination
