from engine.output_planner import OUTPUT_TYPES, plan_four_outputs


def test_four_outputs_have_distinct_editorial_intents_and_evidence_keywords():
    transcript = [{"start": 0, "end": 4, "text": "تجميعة كمبيوتر وكرت شاشة للألعاب"}]
    plan = plan_four_outputs(
        transcript,
        [],
        [
            {"start": 0, "end": 10, "title": "hook"},
            {"start": 20, "end": 30, "title": "promo"},
            {"start": 40, "end": 70, "title": "story"},
        ],
        "ar",
    )
    assert tuple(plan["outputs"]) == OUTPUT_TYPES
    assert plan["outputs"]["promo_hook"]["purpose"] != plan["outputs"]["promo"]["purpose"]
    assert plan["outputs"]["story"]["purpose"] != plan["outputs"]["promo"]["purpose"]
    assert "تجميعة" in plan["evidence_keywords"]
    assert "بورصة" not in plan["evidence_keywords"]
    assert plan["outputs"]["full_original"]["preserve_source_exactly"] is True


def test_director_plans_are_mapped_by_type_not_candidate_order():
    transcript = [{"text": "forex risk"}]
    director = {
        "promo_hook": {"start": 4, "end": 10, "title": "Hook"},
        "promo": {"start": 20, "end": 38, "title": "Promo"},
        "story": {"start": 50, "end": 82, "title": "Story"},
    }
    plan = plan_four_outputs(transcript, [], [], "en", director_plans=director)
    assert plan["outputs"]["promo_hook"]["start"] == 4
    assert plan["outputs"]["promo"]["start"] == 20
    assert plan["outputs"]["story"]["start"] == 50
    assert plan["profiles"][0] == "Finance"
