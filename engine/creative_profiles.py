from __future__ import annotations

from typing import Any

CREATIVE_PROFILES: dict[str, dict[str, Any]] = {
    "Gaming": {
        "keywords": ["game", "gaming", "fps", "gpu", "cpu", "rtx", "pc", "controller", "emulator", "case", "build", "performance"],
        "ar_keywords": ["لعبة", "ألعاب", "كرت شاشة", "معالج", "تجميعة", "كيسة", "دراع", "محاكي", "أداء"],
        "hook_styles": ["show the strongest moment first", "contrast expectation and result", "use a short challenge question"],
        "commercial_terms": ["graphics card", "PC build", "controller", "emulator", "performance", "price to performance"],
        "safe_overlays": ["كرت شاشة", "أفضل تجميعة", "أداء مقابل السعر", "هل جهازك يقدر؟"],
        "music": {"energy": "high", "intro_seconds": 0.6, "duck_under_speech_db": -14},
    },
    "Finance": {
        "keywords": ["stock", "stocks", "forex", "market", "trading", "bitcoin", "currency", "risk", "portfolio"],
        "ar_keywords": ["بورصة", "أسهم", "فوركس", "عملات", "سوق", "تداول", "مخاطر", "محفظة", "تحليل"],
        "hook_styles": ["state the evidence and time frame", "separate fact from scenario", "show risk before reward"],
        "commercial_terms": ["stocks", "forex", "currency", "market analysis", "risk management"],
        "safe_overlays": ["أسهم", "فوركس", "عملات", "تحليل السوق", "إدارة المخاطر"],
        "music": {"energy": "medium", "intro_seconds": 0.5, "duck_under_speech_db": -18},
    },
    "Business": {
        "keywords": ["business", "startup", "sales", "marketing", "customer", "product", "strategy", "profit"],
        "ar_keywords": ["أعمال", "مشروع", "تسويق", "مبيعات", "عميل", "منتج", "استراتيجية", "ربح"],
        "hook_styles": ["lead with the business problem", "show the decision and result", "end with a useful next step"],
        "commercial_terms": ["business strategy", "marketing", "sales", "product", "customer growth"],
        "safe_overlays": ["فكرة مشروع", "استراتيجية تسويق", "زيادة المبيعات", "قرار مهم"],
        "music": {"energy": "medium", "intro_seconds": 0.5, "duck_under_speech_db": -16},
    },
    "General": {
        "keywords": [], "ar_keywords": [],
        "hook_styles": ["lead with the clearest evidence", "preserve context before the conclusion"],
        "commercial_terms": [], "safe_overlays": [],
        "music": {"energy": "adaptive", "intro_seconds": 0.5, "duck_under_speech_db": -16},
    },
}


def detect_profiles(text: str) -> list[str]:
    haystack = text.casefold()
    scored = []
    for name, profile in CREATIVE_PROFILES.items():
        if name == "General":
            continue
        words = [*profile["keywords"], *profile["ar_keywords"]]
        score = sum(1 for word in words if word.casefold() in haystack)
        if score:
            scored.append((score, name))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [name for _score, name in scored[:2]] or ["General"]


def evidence_keywords(text: str, profile_names: list[str]) -> list[str]:
    haystack = text.casefold()
    values: list[str] = []
    for name in profile_names:
        profile = CREATIVE_PROFILES.get(name, CREATIVE_PROFILES["General"])
        for word in [*profile["keywords"], *profile["ar_keywords"]]:
            if word.casefold() in haystack and word not in values:
                values.append(word)
    return values[:20]
