from __future__ import annotations

from typing import Any
from engine.creative_profiles import detect_profiles, evidence_keywords

OUTPUT_TYPES = ("promo_hook", "promo_story", "promo_value", "full_original")


def plan_four_outputs(transcript: list[dict], scenes: list[dict], promo_candidates: list[dict], language: str = "auto") -> dict[str, Any]:
    text = " ".join(str(row.get("text", "")) for row in transcript)
    scene_text = " ".join(str((row.get("visual") or {}).get("summary", "")) for row in scenes)
    evidence = f"{text} {scene_text}".strip()
    profiles = detect_profiles(evidence)
    keywords = evidence_keywords(evidence, profiles)
    candidates = list(promo_candidates[:3])
    while len(candidates) < 3:
        candidates.append({"status": "pending", "reason": "insufficient evidence or scene candidates"})
    labels = {
        "promo_hook": "Strongest evidence-led hook",
        "promo_story": "Complete short story with context",
        "promo_value": "Practical value or commercial insight",
    }
    outputs: dict[str, Any] = {}
    for output_type, candidate in zip(("promo_hook", "promo_story", "promo_value"), candidates):
        item = {"type": output_type, "label": labels[output_type], "profiles": profiles, "keywords": keywords, "language": language}
        item.update(candidate)
        outputs[output_type] = item
    outputs["full_original"] = {
        "type": "full_original",
        "label": "Full original with context preserved",
        "profiles": profiles,
        "keywords": keywords,
        "language": language,
        "status": "planned",
    }
    return {"schema_version": 1, "language": language, "profiles": profiles, "evidence_keywords": keywords, "outputs": outputs}
