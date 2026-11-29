from __future__ import annotations

import json
from pathlib import Path

from engine.promos import choose_promos, rank_scene_candidates, write_promo_plan
from engine.scenes import build_scenes, detect_scene_boundaries, extract_scene_frames, scenes_to_json
from engine.vision import VisionAnalyzer


def analyze_video_scenes(input_path: str, duration: float, workspace: str | Path, vision: VisionAnalyzer | None = None, count: int = 3, transcript: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    root = Path(workspace).resolve()
    frames = root / "scene_frames"
    boundaries = detect_scene_boundaries(input_path)
    scenes = extract_scene_frames(input_path, build_scenes(duration, boundaries), frames)
    analyzer = vision or VisionAnalyzer()
    analyzed = []
    unload_ok = True
    try:
        for scene in scenes:
            scene.visual = analyzer.analyze(scene.frame_path or "", scene.start, scene.end)
            analyzed.append(scene)
    finally:
        close = getattr(analyzer, "close", None)
        if callable(close):
            try:
                unload_ok = bool(close())
            except Exception:
                unload_ok = False
    scene_json = scenes_to_json(analyzed)
    if not unload_ok:
        for scene in scene_json:
            scene["model_unload_warning"] = "Ollama did not confirm that the vision model was unloaded"
    (root / "scene_analysis.json").write_text(json.dumps(scene_json, ensure_ascii=False, indent=2), encoding="utf-8")
    promos = choose_promos(rank_scene_candidates(scene_json, transcript=transcript), count=count)
    write_promo_plan(promos, root / "promo_plan.json")
    return scene_json, [{"start": p.start, "end": p.end, "score": p.score, "hook": p.hook, "reason": p.reason} for p in promos]
