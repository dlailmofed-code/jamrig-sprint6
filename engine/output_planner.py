from __future__ import annotations

from typing import Any

from engine.creative_profiles import (
    CREATIVE_PROFILES,
    detect_profiles,
    evidence_keywords,
    overlay_suggestions,
)

OUTPUT_TYPES = ("promo_hook", "promo", "story", "full_original")

_OUTPUT_INTENTS = {
    "promo_hook": {
        "label": "Hook / خطاف",
        "purpose": "Lead with the clearest proven moment; create curiosity without changing its meaning.",
        "duration_seconds": [5, 15],
    },
    "promo": {
        "label": "Promo / ترويجي",
        "purpose": "A concise standalone teaser with a clear benefit and truthful call to action.",
        "duration_seconds": [15, 35],
    },
    "story": {
        "label": "Story / قصة",
        "purpose": "A self-contained beginning, development and payoff; retain enough context to understand it.",
        "duration_seconds": [25, 60],
    },
    "full_original": {
        "label": "Full Original / كامل",
        "purpose": "Preserve the complete source from first to last frame without cuts, overlays or added audio.",
        "duration_seconds": None,
    },
}


def _assign_candidates(candidates: list[dict], director_plans: dict | None) -> dict[str, dict]:
    assigned: dict[str, dict] = {}
    if isinstance(director_plans, dict):
        for output_type in OUTPUT_TYPES[:3]:
            item = director_plans.get(output_type)
            if isinstance(item, dict):
                assigned[output_type] = dict(item)
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        output_type = candidate.get("type")
        if output_type in OUTPUT_TYPES[:3] and output_type not in assigned:
            assigned[output_type] = dict(candidate)
    untyped = [c for c in candidates if isinstance(c, dict) and c.get("type") not in OUTPUT_TYPES[:3]]
    for output_type, candidate in zip(OUTPUT_TYPES[:3], untyped):
        if output_type not in assigned:
            assigned[output_type] = dict(candidate)
    return assigned


def plan_four_outputs(
    transcript: list[dict],
    scenes: list[dict],
    promo_candidates: list[dict],
    language: str = "auto",
    *,
    profile: str | None = None,
    director_plans: dict | None = None,
    full_original_path: str | None = None,
) -> dict[str, Any]:
    text = " ".join(str(row.get("text", "")) for row in transcript if isinstance(row, dict))
    scene_text = " ".join(
        str((row.get("visual") or {}).get("summary", ""))
        for row in scenes if isinstance(row, dict) and isinstance(row.get("visual") or {}, dict)
    )
    evidence = f"{text} {scene_text}".strip()
    detected_profiles = detect_profiles(evidence)
    if profile and profile.casefold() not in {"auto", "general"}:
        selected_profile = next(
            (name for name in CREATIVE_PROFILES if name.casefold() == profile.casefold()), None
        )
        if selected_profile:
            profiles = [selected_profile, *[name for name in detected_profiles if name != selected_profile]][:2]
        else:
            profiles = detected_profiles
    else:
        profiles = detected_profiles
    keywords = evidence_keywords(evidence, profiles)
    overlays = overlay_suggestions(evidence, profiles)
    primary = CREATIVE_PROFILES.get(profiles[0], CREATIVE_PROFILES["General"])
    guidance = {
        "hook_styles": primary.get("hook_styles", []),
        "editing_rules": primary.get("editing_rules", []),
        "music_profile": primary.get("music", {}),
    }
    assigned = _assign_candidates(list(promo_candidates or []), director_plans)
    outputs: dict[str, Any] = {}

    for output_type in OUTPUT_TYPES[:3]:
        intent = _OUTPUT_INTENTS[output_type]
        item: dict[str, Any] = {
            "type": output_type,
            "label": intent["label"],
            "purpose": intent["purpose"],
            "target_duration_seconds": intent["duration_seconds"],
            "profiles": profiles,
            "editing_guidance": guidance,
            "evidence_keywords": keywords,
            "suggested_overlays": overlays,
            "language": language,
            "status": "pending",
            "reason": "Needs transcript or scene evidence and a distinct valid source interval.",
        }
        candidate = assigned.get(output_type)
        if candidate:
            item.update(candidate)
            item["type"] = output_type
            item["label"] = intent["label"]
            item["purpose"] = intent["purpose"]
            item["target_duration_seconds"] = intent["duration_seconds"]
            item["profiles"] = profiles
            item["editing_guidance"] = guidance
            item["evidence_keywords"] = keywords
            item["suggested_overlays"] = overlays
            item["language"] = language
            item.setdefault("status", "planned")
        if "overlay_text" not in item:
            item["overlay_text"] = ""
        if "keywords" not in item:
            item["keywords"] = keywords[:6]
        outputs[output_type] = item

    full = {
        "type": "full_original",
        "label": _OUTPUT_INTENTS["full_original"]["label"],
        "purpose": _OUTPUT_INTENTS["full_original"]["purpose"],
        "target_duration_seconds": None,
        "profiles": profiles,
        "editing_guidance": guidance,
        "evidence_keywords": keywords,
        "suggested_overlays": overlays,
        "language": language,
        "status": "planned",
        "start": 0.0,
        "end": None,
        "preserve_source_exactly": True,
    }
    if full_original_path:
        full["path"] = full_original_path
    outputs["full_original"] = full
    return {
        "schema_version": 2,
        "language": language,
        "profiles": profiles,
        "evidence_keywords": keywords,
        "suggested_overlays": overlays,
        "outputs": outputs,
        "principles": [
            "Every short output must use its own source interval and editorial purpose.",
            "Overlay terms must be relevant to the actual transcript or visible scene evidence.",
            "Never promise search ranking; review titles, descriptions and tags for accuracy before publishing.",
        ],
    }
