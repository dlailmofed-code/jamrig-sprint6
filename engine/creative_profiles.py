from __future__ import annotations

import re
from typing import Any

CREATIVE_PROFILES: dict[str, dict[str, Any]] = {
    "Gaming": {
        "keywords": ["game", "gaming", "gameplay", "fps", "gpu", "cpu", "rtx", "pc", "controller", "emulator", "case", "build", "performance"],
        "ar_keywords": ["لعبة", "ألعاب", "كرت شاشة", "معالج", "تجميعة", "كيسة", "دراع", "محاكي", "أداء"],
        "hook_styles": ["open on the verified clutch, surprising result or challenge", "show setup then payoff", "preserve enough gameplay context to understand the moment"],
        "editing_rules": ["prioritize readable gameplay and reaction; avoid random zooms", "use fast cuts only when they clarify action", "keep game audio and speech intelligible"],
        "commercial_terms": ["graphics card", "PC build", "controller", "emulator", "performance", "price to performance"],
        "safe_overlays": ["كرت شاشة", "تجميعة كمبيوتر", "أداء مقابل السعر", "دراع", "محاكي"],
        "music": {"energy": "high/adaptive", "intro_seconds": 0.6, "duck_under_speech_db": -14},
    },
    "Finance": {
        "keywords": ["stock", "stocks", "forex", "market", "trading", "bitcoin", "currency", "risk", "portfolio", "shares"],
        "ar_keywords": ["بورصة", "أسهم", "فوركس", "عملات", "سوق", "تداول", "مخاطر", "محفظة", "تحليل"],
        "hook_styles": ["state the evidence, source and time frame", "separate reported fact from scenario or opinion", "show risk and uncertainty before any potential reward"],
        "editing_rules": ["retain dates, units, caveats and the speaker's uncertainty", "never turn commentary into a buy/sell instruction", "do not imply returns or certainty that the source does not establish"],
        "commercial_terms": ["stocks", "forex", "currency", "market analysis", "risk management"],
        "safe_overlays": ["أسهم", "فوركس", "عملات", "تحليل السوق", "إدارة المخاطر"],
        "music": {"energy": "medium/subtle", "intro_seconds": 0.5, "duck_under_speech_db": -18},
    },
    "Business": {
        "keywords": ["business", "startup", "sales", "marketing", "customer", "product", "strategy", "profit", "revenue"],
        "ar_keywords": ["أعمال", "مشروع", "تسويق", "مبيعات", "عميل", "منتج", "استراتيجية", "ربح"],
        "hook_styles": ["lead with the real business problem", "show the decision, evidence and result", "end with a useful next step rather than a vague promise"],
        "editing_rules": ["keep figures, conditions and cause-and-effect intact", "distinguish an example from a general result", "use product terms only when present in the source"],
        "commercial_terms": ["business strategy", "marketing", "sales", "product", "customer growth"],
        "safe_overlays": ["فكرة مشروع", "استراتيجية تسويق", "مبيعات", "قرار مهم"],
        "music": {"energy": "medium/clean", "intro_seconds": 0.5, "duck_under_speech_db": -16},
    },
    "Technology": {
        "keywords": ["software", "hardware", "computer", "laptop", "phone", "app", "technology", "tech", "device"],
        "ar_keywords": ["تقنية", "برنامج", "كمبيوتر", "حاسوب", "لابتوب", "هاتف", "تطبيق", "جهاز"],
        "hook_styles": ["show the device or result first", "state the exact problem the feature solves", "compare only when the source provides a fair basis"],
        "editing_rules": ["keep product names, version numbers and interface labels readable", "do not fabricate benchmark or compatibility claims"],
        "commercial_terms": ["device", "software", "app", "computer", "technology"],
        "safe_overlays": ["تطبيق", "برنامج", "كمبيوتر", "هاتف", "تقنية"],
        "music": {"energy": "medium/clean", "intro_seconds": 0.5, "duck_under_speech_db": -16},
    },
    "Education": {
        "keywords": ["lesson", "tutorial", "learn", "course", "explain", "study", "teach", "education"],
        "ar_keywords": ["شرح", "تعليم", "درس", "تعلم", "دورة", "معلومة", "طريقة"],
        "hook_styles": ["open with the question or learning outcome", "show the worked example before the explanation", "finish with a concise takeaway"],
        "editing_rules": ["preserve definitions, steps and necessary examples", "avoid cutting qualifiers that make a lesson incorrect"],
        "commercial_terms": ["course", "lesson", "tutorial", "training"],
        "safe_overlays": ["شرح", "درس", "طريقة", "معلومة"],
        "music": {"energy": "low/adaptive", "intro_seconds": 0.4, "duck_under_speech_db": -20},
    },
    "Entertainment": {
        "keywords": ["comedy", "movie", "film", "music", "reaction", "entertainment", "show", "funny"],
        "ar_keywords": ["ترفيه", "كوميديا", "فيلم", "مسلسل", "موسيقى", "مضحك", "رد فعل"],
        "hook_styles": ["lead with the genuine reaction or payoff", "keep setup close to the punchline", "do not manufacture a reaction"],
        "editing_rules": ["preserve comic timing and reaction pauses", "avoid effects that obscure the original performance"],
        "commercial_terms": ["film", "show", "music", "entertainment"],
        "safe_overlays": ["كوميديا", "ترفيه", "فيلم", "مسلسل"],
        "music": {"energy": "adaptive", "intro_seconds": 0.4, "duck_under_speech_db": -16},
    },
    "Sports": {
        "keywords": ["football", "soccer", "basketball", "match", "goal", "race", "sport", "athlete", "team"],
        "ar_keywords": ["كرة", "مباراة", "هدف", "رياضة", "لاعب", "فريق", "سباق"],
        "hook_styles": ["open on the decisive play, then include the setup", "show the complete action before replay", "keep score and match context visible"],
        "editing_rules": ["do not reorder play in a way that changes cause and effect", "preserve score/time information when relevant"],
        "commercial_terms": ["match", "team", "athlete", "sports"],
        "safe_overlays": ["مباراة", "هدف", "فريق", "رياضة"],
        "music": {"energy": "high/adaptive", "intro_seconds": 0.5, "duck_under_speech_db": -16},
    },
    "Health": {
        "keywords": ["health", "medical", "doctor", "fitness", "nutrition", "symptom", "treatment", "exercise"],
        "ar_keywords": ["صحة", "طبيب", "علاج", "أعراض", "تغذية", "لياقة", "تمرين"],
        "hook_styles": ["state the practical question without sensationalizing", "keep evidence, limits and safety caveats together", "avoid presenting an anecdote as medical advice"],
        "editing_rules": ["never remove warnings, dosage context or uncertainty", "do not invent a diagnosis or treatment claim"],
        "commercial_terms": ["health", "fitness", "nutrition", "medical"],
        "safe_overlays": ["صحة", "تغذية", "لياقة", "تمرين"],
        "music": {"energy": "low/adaptive", "intro_seconds": 0.4, "duck_under_speech_db": -20},
    },
    "Travel": {
        "keywords": ["travel", "hotel", "flight", "airport", "city", "trip", "tour", "destination"],
        "ar_keywords": ["سفر", "فندق", "رحلة", "مطار", "مدينة", "سياحة", "وجهة"],
        "hook_styles": ["open with the strongest real place view", "pair location with a concrete tip", "preserve dates, prices and conditions when shown"],
        "editing_rules": ["do not imply a location or service was visited if footage does not show it", "keep itinerary details legible"],
        "commercial_terms": ["hotel", "flight", "tour", "destination"],
        "safe_overlays": ["سفر", "فندق", "رحلة", "مدينة"],
        "music": {"energy": "medium/adaptive", "intro_seconds": 0.5, "duck_under_speech_db": -16},
    },
    "Food": {
        "keywords": ["food", "recipe", "cooking", "restaurant", "ingredient", "meal", "chef", "taste"],
        "ar_keywords": ["طعام", "وصفة", "طبخ", "مطعم", "مكونات", "وجبة", "طعم"],
        "hook_styles": ["show the finished dish or key technique first", "keep ingredient and quantity context", "end on the result or tasting reaction"],
        "editing_rules": ["do not omit food-safety steps or change ingredient amounts", "keep close-ups stable and understandable"],
        "commercial_terms": ["recipe", "restaurant", "meal", "food"],
        "safe_overlays": ["وصفة", "طبخ", "مطعم", "وجبة"],
        "music": {"energy": "medium/warm", "intro_seconds": 0.4, "duck_under_speech_db": -18},
    },
    "General": {
        "keywords": [], "ar_keywords": [],
        "hook_styles": ["lead with the clearest evidence", "preserve context before the conclusion"],
        "editing_rules": ["clarity before speed", "do not invent facts or change the speaker's meaning"],
        "commercial_terms": [], "safe_overlays": [],
        "music": {"energy": "adaptive", "intro_seconds": 0.5, "duck_under_speech_db": -16},
    },
}


def _contains_term(text: str, term: str) -> bool:
    term = term.casefold().strip()
    if not term:
        return False
    if term.isascii() and term.replace(" ", "").isalnum():
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def detect_profiles(text: str) -> list[str]:
    haystack = text.casefold()
    scored = []
    for name, profile in CREATIVE_PROFILES.items():
        if name == "General":
            continue
        terms = [*profile["keywords"], *profile["ar_keywords"]]
        score = sum(1 for word in terms if _contains_term(haystack, word))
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
            if _contains_term(haystack, word) and word not in values:
                values.append(word)
    return values[:20]


def overlay_suggestions(text: str, profile_names: list[str]) -> list[str]:
    """Return only category terms that are explicitly present in transcript/scene evidence."""
    haystack = text.casefold()
    suggestions: list[str] = []
    for name in profile_names:
        profile = CREATIVE_PROFILES.get(name, CREATIVE_PROFILES["General"])
        for term in profile.get("safe_overlays", []):
            if _contains_term(haystack, term) and term not in suggestions:
                suggestions.append(term)
    return suggestions[:8]
