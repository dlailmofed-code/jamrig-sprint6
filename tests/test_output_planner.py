from engine.output_planner import plan_four_outputs


def test_four_outputs_have_distinct_editorial_intents_and_evidence_keywords():
    transcript = [{"start": 0, "end": 4, "text": "تجميعة كمبيوتر وكرت شاشة للألعاب"}]
    plan = plan_four_outputs(
        transcript,
        [],
        [
            {"start": 0, "end": 2, "title": "hook"},
            {"start": 0, "end": 4, "title": "story"},
            {"start": 1, "end": 4, "title": "value"},
        ],
        "ar",
    )
    assert set(plan["outputs"]) == {"promo_hook", "promo_story", "promo_value", "full_original"}
    assert plan["outputs"]["promo_hook"]["label"] != plan["outputs"]["promo_story"]["label"]
    assert "تجميعة" in plan["evidence_keywords"]
    assert "بورصة" not in plan["evidence_keywords"]
