from pathlib import Path

from core.progress import ProgressEvent, ProgressStage
from core.jobs import JobStore
from engine.media import MediaInfo
import engine.pipeline as pipeline


def test_pipeline_emits_stage_milestones(tmp_path: Path, monkeypatch):
    source = tmp_path / "sample.mp4"
    source.write_bytes(b"fixture")
    info = MediaInfo(
        path=str(source), duration_seconds=10.0, width=640, height=360,
        fps=30.0, video_codec="h264", audio_codec=None,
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
        pipeline,
        "analyze_video_scenes",
        lambda *_args, **_kwargs: (
            [{"visual": {"source": "fallback"}}],
            [{"start": 1.0, "end": 3.0, "score": 0.5}],
        ),
    )
    monkeypatch.setattr(pipeline, "render_promo", create_output)
    quality_calls = []
    monkeypatch.setattr(
        pipeline, "check_outputs",
        lambda outputs, dimensions, require_audio: quality_calls.append(require_audio) or {
            "ok": False, "outputs": {"youtube": {"ok": False, "errors": ["fixture_quality_failure"]}},
        },
    )

    events: list[ProgressEvent] = []
    job_store = JobStore(tmp_path / "jobs")
    job_dir = job_store.create(input_path=source, config={"output_dir": str(tmp_path / "out")})
    report = pipeline.process_video(
        str(source), str(tmp_path / "out"), ["youtube"],
        analyze_scenes=True, shorts_count=1,
        progress_callback=events.append,
        job_dir=job_dir,
    )

    assert report["status"] == "completed_with_errors"
    assert "فشل فحص جودة" in report["quality_error_message"]
    assert job_store.read_metadata(job_dir)["status"] == "completed_with_errors"
    assert quality_calls == [False]
    assert [event.overall_percent for event in events] == sorted(event.overall_percent for event in events)
    assert events[0].stage is ProgressStage.RENDER
    assert events[-1].overall_percent == 100.0
    assert events[-1].status == "completed"
    assert any(event.stage is ProgressStage.SCENES and event.status == "completed" for event in events)
    assert Path(report["outputs"]["youtube"]).is_file()
    assert Path(report["outputs"]["full_original"]).read_bytes() == source.read_bytes()
    assert report["outputs"]["promo_01"]
    assert any("vision_fallback_used" in warning for warning in report["warnings"])
