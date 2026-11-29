from engine.promos import choose_promos, rank_scene_candidates
from engine.scenes import build_scenes
from engine.vision import VisionAnalyzer


def test_build_scenes_and_promos():
    scenes = build_scenes(60, [0, 10, 25, 40])
    assert len(scenes) == 4
    analyzed = [{"start": s.start, "end": s.end, "visual": {"visual_hook": 0.8, "energy": 0.7, "summary": "product result"}} for s in scenes]
    ranked = rank_scene_candidates(analyzed, [{"start": 10, "end": 20, "text": "المشكلة والحل والنتيجة"}])
    assert ranked and ranked[0].score > 0
    assert len(choose_promos(ranked, 3)) <= 3


def test_vision_fallback_is_safe():
    result = VisionAnalyzer().analyze("missing-frame.jpg", 0, 2)
    assert result["source"] == "fallback"
    assert 0 <= result["visual_hook"] <= 1
