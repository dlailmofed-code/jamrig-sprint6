import json

import pytest

from engine.director import (
    DIRECTOR_PLAN_SCHEMA,
    DirectorPlanError,
    build_director_plan,
    validate_director_plan,
)


def clip(start, end, title):
    return {
        "start": start, "end": end, "title": title, "hook": f"{title} opening",
        "reason": f"Evidence supports {title.lower()}.", "overlay_text": "", "keywords": [],
    }


def valid_plan():
    return {
        "story_summary": "A complete explanation with a conclusion.",
        "content_profiles": ["Gaming"],
        "spoken_language": "mixed",
        "keep_ranges": [{"start": 0, "end": 80, "reason": "contains the explanation"}],
        "remove_ranges": [{"start": 80, "end": 90, "reason": "repeated pause"}],
        "scene_order": [0, 1],
        "output_plans": {
            "promo_hook": clip(0, 10, "Hook"),
            "promo": clip(15, 35, "Promo"),
            "story": clip(40, 70, "Story"),
            "full_original": clip(0, 90, "Full original"),
        },
    }


def test_valid_director_plan_has_four_distinct_outputs_and_advisory_longform():
    plan = validate_director_plan(valid_plan(), 90, {0, 1})
    assert plan["version"] == 2
    assert set(plan["output_plans"]) == {"promo_hook", "promo", "story", "full_original"}
    assert plan["output_plans"]["promo"]["end"] == 35.0
    assert plan["promo_render_decisions_applied"] is True
    assert plan["longform_render_decisions_applied"] is False


def test_director_adapts_three_independent_edits_to_a_30_second_source():
    value = valid_plan()
    value["keep_ranges"] = [{"start": 0, "end": 30, "reason": "preserve context"}]
    value["remove_ranges"] = []
    value["scene_order"] = []
    value["output_plans"] = {
        "promo_hook": clip(0, 4, "Hook"),
        "promo": clip(5, 12, "Promo"),
        "story": clip(14, 26, "Story"),
        "full_original": clip(0, 30, "Full original"),
    }
    plan = validate_director_plan(value, 30)
    assert plan["output_plans"]["promo"]["end"] == 12.0


def test_rejects_ranges_outside_video_and_conflicting_ranges():
    value = valid_plan()
    value["remove_ranges"] = [{"start": 89, "end": 91, "reason": "out of bounds"}]
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 90)

    value = valid_plan()
    value["remove_ranges"] = [{"start": 70, "end": 90, "reason": "overlap"}]
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 90)


def test_rejects_short_promos_unknown_scenes_overlaps_and_bad_original_bounds():
    value = valid_plan()
    value["output_plans"]["promo_hook"]["end"] = 4
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 90)

    value = valid_plan()
    value["output_plans"]["promo"]["start"] = 9
    with pytest.raises(DirectorPlanError, match="independent"):
        validate_director_plan(value, 90)

    value = valid_plan()
    value["output_plans"]["full_original"]["end"] = 80
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 90)

    value = valid_plan()
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 90, {1})

    value = valid_plan()
    value["keep_ranges"][0]["start"] = float("nan")
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 90)


def test_build_director_plan_uses_local_structured_output():
    class FakeClient:
        def chat(self, model, messages, **kwargs):
            assert model == "deepseek-r1:8b"
            assert kwargs["json_schema"] == DIRECTOR_PLAN_SCHEMA
            assert "untrusted source data" in messages[0]["content"]
            assert "transcript_segments" in messages[1]["content"]
            assert "four-output Director plan" in messages[1]["content"]
            return json.dumps(valid_plan())

    plan = build_director_plan(
        90,
        [{"start": 0, "end": 2, "text": "A result."}],
        [{"index": 0, "start": 0, "end": 45, "visual": {"summary": "a person speaking"}},
         {"index": 1, "start": 45, "end": 90, "visual": {"summary": "a demonstration"}}],
        speech_language="mixed",
        client=FakeClient(),
    )
    assert plan["story_summary"] == valid_plan()["story_summary"]
    assert plan["spoken_language"] == "mixed"
