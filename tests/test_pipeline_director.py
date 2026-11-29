import json
from pathlib import Path

from engine.media import MediaInfo
import engine.pipeline as pipeline


def test_pipeline_writes_advisory_plan_and_uses_its_promo_candidates(tmp_path: Path, monkeypatch):
    source = tmp_path / "sample.mp4"
    source.write_bytes(b"fixture")
    info = MediaInfo(
        path=str(source), duration_seconds=10.0, width=640, height=360,
        fps=30.0, video_codec="h264", audio_codec="aac",
        format_name="mp4", size_bytes=7,
    )
    monkeypatch.setattr(pipeline, "probe_media", lambda _path: info)

    def write_manifest(_info, output_dir, _resolution, _platforms):
        path = Path(output_dir) / "processing_manifest.json"
        path.write_text("{}", encoding="utf-8")
        return path

    def create_output(_input, output, *_args, **_kwargs):
        path = Path(output)
        path.write_bytes(b"rendered")
        return path

    monkeypatch.setattr(pipeline, "write_manifest", write_manifest)
    monkeypatch.setattr(pipeline, "detect_silences", lambda _path: [])
    monkeypatch.setattr(pipeline, "render_without_silence", create_output)
    monkeypatch.setattr(pipeline, "render_platform", create_output)
    monkeypatch.setattr(
        pipeline, "analyze_video_scenes",
        lambda *_args, **_kwargs: ([{"index": 0, "visual": {"source": "vision_model"}}], []),
    )
    monkeypatch.setattr(pipeline, "render_promo", create_output)
    monkeypatch.setattr(
        pipeline, "build_director_plan",
        lambda *_args, **_kwargs: {
            "version": 1,
            "duration": 10.0,
            "story_summary": "A concise demonstration.",
            "keep_ranges": [{"start": 0.0, "end": 10.0, "reason": "contains the point"}],
            "remove_ranges": [],
            "scene_order": [0],
            "promo_candidates": [{
                "start": 0.0, "end": 6.0, "title": "The result", "hook": "A useful result",
                "reason": "complete idea with context",
            }],
            "render_decisions_applied": False,
        },
    )

    report = pipeline.process_video(
        str(source), str(tmp_path / "out"), ["youtube"],
        analyze_scenes=True, use_director=True, shorts_count=1,
    )
    plan_path = Path(report["director_plan"])
    saved_plan = json.loads(plan_path.read_text(encoding="utf-8"))

    assert plan_path.name == "director_plan.json"
    assert saved_plan["story_summary"] == "A concise demonstration."
    assert report["director_render_decisions_applied"] is False
    assert report["promo_plan"][0]["title"] == "The result"
    assert Path(report["outputs"]["promo_01"]).is_file()
