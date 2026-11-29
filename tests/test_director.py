import json

import pytest

from engine.director import (
    DIRECTOR_PLAN_SCHEMA,
    DirectorPlanError,
    build_director_plan,
    validate_director_plan,
)


def valid_plan():
    return {
        "story_summary": "A short explanation with a conclusion.",
        "keep_ranges": [{"start": 0, "end": 18, "reason": "contains the explanation"}],
        "remove_ranges": [{"start": 18, "end": 20, "reason": "repeated pause"}],
        "scene_order": [0, 1],
        "promo_candidates": [{
            "start": 2, "end": 12, "title": "A clear result", "hook": "See the result",
            "reason": "complete point with context",
        }],
    }


def test_valid_director_plan_is_normalized_and_advisory():
    plan = validate_director_plan(valid_plan(), 20, {0, 1})
    assert plan["version"] == 1
    assert plan["duration"] == 20.0
    assert plan["promo_candidates"][0]["end"] == 12.0
    assert plan["render_decisions_applied"] is False


def test_rejects_ranges_outside_video_and_conflicting_ranges():
    value = valid_plan()
    value["remove_ranges"] = [{"start": 19, "end": 21, "reason": "out of bounds"}]
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 20)

    value = valid_plan()
    value["remove_ranges"] = [{"start": 10, "end": 20, "reason": "overlap"}]
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 20)


def test_rejects_short_promos_unknown_scenes_and_nonfinite_values():
    value = valid_plan()
    value["promo_candidates"][0]["end"] = 6
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 20)

    value = valid_plan()
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 20, {1})

    value = valid_plan()
    value["keep_ranges"][0]["start"] = float("nan")
    with pytest.raises(DirectorPlanError):
        validate_director_plan(value, 20)


def test_build_director_plan_uses_local_structured_output():
    class FakeClient:
        def chat(self, model, messages, **kwargs):
            assert model == "deepseek-r1:8b"
            assert kwargs["json_schema"] == DIRECTOR_PLAN_SCHEMA
            assert "untrusted source data" in messages[0]["content"]
            assert "transcript_segments" in messages[1]["content"]
            return json.dumps(valid_plan())

    plan = build_director_plan(
        20,
        [{"start": 0, "end": 2, "text": "A result."}],
        [{"index": 0, "start": 0, "end": 10, "visual": {"summary": "a person speaking"}},
         {"index": 1, "start": 10, "end": 20, "visual": {"summary": "a demonstration"}}],
        client=FakeClient(),
    )
    assert plan["story_summary"] == valid_plan()["story_summary"]
