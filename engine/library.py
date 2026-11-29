from __future__ import annotations

import json
from pathlib import Path
from typing import Any

LIBRARY_VERSION = 1

_DEFAULT_CATEGORIES = (
    "Gaming", "PC Hardware", "Computer Builds", "Technology", "Business",
    "Management", "Stock Market", "Finance Education", "Storytelling", "Thriller",
    "Action", "Entertainment", "Comedy", "Education", "Content Creation",
    "Article Writing", "Project Development", "Marketing", "Product Promotion",
)


def default_library() -> dict[str, Any]:
    return {
        "version": LIBRARY_VERSION,
        "categories": {
            name: {
                "keywords": [name.lower()],
                "editing_principles": ["preserve context", "use evidence-backed hooks", "avoid invented claims"],
                "hook_patterns": ["The most important moment", "What happened next?"],
                "outro_patterns": ["Watch the full story", "Follow for more"],
                "music_rules": {"energy": "adaptive", "avoid_lyrics_under_speech": True},
                "audience": ["general"],
                "hashtags": [],
            }
            for name in _DEFAULT_CATEGORIES
        },
        "evergreen_principles": [
            "clarity before speed",
            "keep evidence and conclusions",
            "do not cut context that changes meaning",
            "captions must remain inside platform safe zones",
        ],
        "updated_at": None,
        "sources": [],
    }


def load_library(path: str | Path | None = None) -> dict[str, Any]:
    if path is None:
        return default_library()
    target = Path(path)
    if not target.exists():
        data = default_library()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return data
    try:
        value = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Could not read editorial library: {exc}") from exc
    if not isinstance(value, dict) or not isinstance(value.get("categories"), dict):
        raise ValueError("Editorial library must contain a categories object")
    return value


def infer_categories(text: str, library: dict[str, Any] | None = None) -> list[str]:
    library = library or default_library()
    haystack = text.casefold()
    scores: list[tuple[int, str]] = []
    for name, spec in library.get("categories", {}).items():
        words = [name, *(spec.get("keywords", []) if isinstance(spec, dict) else [])]
        score = sum(1 for word in words if str(word).casefold() in haystack)
        if score:
            scores.append((score, name))
    scores.sort(key=lambda item: (-item[0], item[1]))
    return [name for _score, name in scores[:3]] or ["General"]
