from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from engine.director import build_director_plan
from engine.brain_report import build_brain_report, write_brain_report
from engine.library import infer_categories, load_library
from engine.media import probe_media, write_manifest
from engine.project_memory import ProjectMemory
from engine.promo_render import render_promo
from engine.quality import check_outputs
from engine.output_planner import plan_four_outputs
from engine.render import detect_silences, render_platform, render_without_silence
from engine.understanding import analyze_video_scenes
from engine.transcribe import transcribe_to_srt
from engine.vision import VisionAnalyzer


ProgressCallback = Callable[[int, str], None]


def _load_transcript(path: Path | None) -> list[dict]:
    if not path or not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("segments", [])
    except (OSError, ValueError):
        return []


def process_video(
    input_path: str,
    output_dir: str,
    platforms: list[str],
    resolution: str = "1080p",
    transcribe: bool = False,
    whisper_model: str = "large-v3-turbo",
    analyze_scenes: bool = False,
    shorts_count: int = 3,
    vision_base_url: str | None = None,
    vision_model: str | None = None,
    progress_callback: ProgressCallback | None = None,
    use_director: bool = False,
    director_model: str = "deepseek-r1:8b",
    profile: str | None = None,
    spoken_language: str = "auto",
) -> dict:
    def report_progress(value: int, stage: str) -> None:
        if progress_callback is not None:
            progress_callback(value, stage)

    source = Path(input_path).resolve()
    destination = Path(output_dir).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    report_progress(3, "probe")
    info = probe_media(source)
    report_progress(8, "manifest")
    manifest = write_manifest(info, destination, resolution, platforms)
    srt = None
    transcript = None
    warnings: list[str] = []
    if transcribe:
        report_progress(15, "transcribe")
        try:
            srt, transcript = transcribe_to_srt(source, destination, whisper_model)
            transcription_meta = json.loads(transcript.read_text(encoding="utf-8"))
            if transcription_meta.get("fallback_reason"):
                warnings.append(
                    "whisper_cpu_fallback: CUDA could not be initialized; transcript metadata contains the reason"
                )
        except RuntimeError as exc:
            warnings.append(str(exc))
    report_progress(30, "silence_detect")
    silences = detect_silences(source)
    clean = destination / f"{source.stem}.clean.mp4"
    report_progress(38, "clean_render")
    render_without_silence(source, clean, info.duration_seconds, silences)
    dims = {"1080p": (1920, 1080), "2k": (2560, 1440), "4k": (3840, 2160)}[resolution.lower()]
    vertical_dims = {"1080p": (1080, 1920), "2k": (1440, 2560), "4k": (2160, 3840)}[resolution.lower()]
    platform_dims = {"youtube": dims, "facebook": dims, "tiktok": vertical_dims, "instagram": vertical_dims}
    outputs = {}
    expected_dimensions: dict[str, tuple[int, int]] = {}
    for index, platform in enumerate(platforms):
        if platform not in platform_dims:
            warnings.append(f"Unknown platform skipped: {platform}")
            continue
        progress = 42 + int(33 * index / max(len(platforms), 1))
        report_progress(progress, f"platform:{platform}")
        target = destination / f"{source.stem}.{platform}.mp4"
        render_platform(clean, target, *platform_dims[platform], fps=info.fps or None, subtitle_path=srt)
        outputs[platform] = str(target)
        expected_dimensions[platform] = platform_dims[platform]

    scene_analysis = None
    promo_plan = []
    transcript_rows = _load_transcript(transcript)
    if analyze_scenes:
        report_progress(78, "scene_analysis")
        try:
            vision = VisionAnalyzer(base_url=vision_base_url, model=vision_model)
            # Analyze the original timeline so scene, transcript, and Director timestamps stay aligned.
            scene_analysis, promo_plan = analyze_video_scenes(str(source), max(0.1, info.duration_seconds), destination / "understanding", vision=vision, count=shorts_count, transcript=transcript_rows)
            if transcript_rows:
                # The current scene pass is visual-first; transcript-aware ranking is kept in promo_plan.json for next render pass.
                (destination / "transcript_for_ranking.json").write_text(json.dumps(transcript_rows, ensure_ascii=False, indent=2), encoding="utf-8")
            if any((scene.get("visual") or {}).get("source") == "fallback" for scene in scene_analysis or []):
                warnings.append("vision_fallback_used: no confirmed vision-model analysis for one or more scenes")
            if any(scene.get("model_unload_warning") for scene in scene_analysis or []):
                warnings.append("vision_model_unload_unconfirmed: check GPU memory before continuing")
        except (RuntimeError, OSError, ValueError) as exc:
            warnings.append(f"scene_analysis_failed:{exc}")
    director_plan = None
    director_plan_path = None
    if use_director:
        report_progress(80, "director_plan")
        if transcript_rows or scene_analysis:
            try:
                silence_rows = [{"start": item.start, "end": item.end} for item in silences]
                director_plan = build_director_plan(
                    info.duration_seconds,
                    transcript_rows,
                    scene_analysis or [],
                    silence_rows,
                    model=director_model,
                )
                director_plan["model"] = director_model
                director_plan_path = destination / "director_plan.json"
                director_plan_path.write_text(
                    json.dumps(director_plan, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                if director_plan["promo_candidates"]:
                    promo_plan = director_plan["promo_candidates"][:shorts_count]
            except (RuntimeError, OSError, ValueError) as exc:
                warnings.append(f"director_plan_failed:{exc}; existing heuristic promo plan retained")
        else:
            warnings.append("director_plan_skipped:no transcript or scene analysis available")
    named_promo_types = ("promo_hook", "promo_story", "promo_value")
    for index, promo in enumerate(promo_plan, start=1):
        report_progress(82 + int(12 * (index - 1) / max(len(promo_plan), 1)), f"promo:{index}")
        target = destination / f"{source.stem}.promo_{index:02d}.mp4"
        render_promo(source, target, promo["start"], promo["end"])
        outputs[f"promo_{index:02d}"] = str(target)
        expected_dimensions[f"promo_{index:02d}"] = (1080, 1920)
        if index <= len(named_promo_types):
            named = named_promo_types[index - 1]
            named_target = destination / f"{source.stem}.{named}.mp4"
            if named_target != target:
                named_target.write_bytes(target.read_bytes())
            outputs[named] = str(named_target)
            expected_dimensions[named] = (1080, 1920)
    output_plan = plan_four_outputs(transcript_rows, scene_analysis or [], promo_plan, spoken_language)
    if profile:
        output_plan["selected_profile"] = profile
    full_original = outputs.get("youtube") or outputs.get("facebook") or str(clean)
    outputs["full_original"] = full_original
    expected_dimensions["full_original"] = platform_dims.get("youtube", dims) if outputs.get("youtube") else (info.width, info.height)
    output_plan["outputs"]["full_original"]["path"] = full_original
    output_plan_path = destination / "four_output_plan.json"
    output_plan_path.write_text(json.dumps(output_plan, ensure_ascii=False, indent=2), encoding="utf-8")
    quality = check_outputs(outputs, expected_dimensions)
    if not quality["ok"]:
        warnings.append("quality_gate_failed: one or more output files did not pass media validation")
    library = load_library(destination / "editorial_library.json")
    evidence_text = " ".join(str(row.get("text", "")) for row in transcript_rows)
    if scene_analysis:
        evidence_text += " " + " ".join(str((row.get("visual") or {}).get("summary", "")) for row in scene_analysis)
    brain = build_brain_report(
        source_metadata=getattr(info, "__dict__", {"path": str(source), "duration_seconds": info.duration_seconds}),
        scenes=scene_analysis or [],
        transcript=transcript_rows,
        outputs=outputs,
        quality=quality,
        warnings=warnings,
        library_version=int(library.get("version", 1)),
        creative_plan=output_plan,
    )
    brain["content_category"] = infer_categories(evidence_text, library)
    brain_json, brain_html = write_brain_report(brain, destination)
    memory = ProjectMemory(destination / "jamrig_memory.sqlite3")
    project_key = source.stem
    memory.upsert_project(project_key, str(source), "completed", str(brain_json), {"resolution": resolution, "outputs": outputs})
    memory.record_event(project_key, "production", "completed", "Quality Gate passed" if quality["ok"] else "Quality Gate reported warnings")
    report_progress(96, "write_report")
    report = {
        "status": "completed",
        "input": str(source),
        "manifest": str(manifest),
        "clean_video": str(clean),
        "silence_count": len(silences),
        "silences": [{"start": s.start, "end": s.end} for s in silences],
        "transcript": str(transcript) if transcript else None,
        "captions": str(srt) if srt else None,
        "scene_count": len(scene_analysis or []),
        "promo_plan": promo_plan,
        "four_output_plan": str(output_plan_path),
        "director_plan": str(director_plan_path) if director_plan_path else None,
        "director_render_decisions_applied": False,
        "outputs": outputs,
        "quality": quality,
        "brain_report": str(brain_json),
        "brain_report_html": str(brain_html),
        "editorial_library": str(destination / "editorial_library.json"),
        "project_memory": str(destination / "jamrig_memory.sqlite3"),
        "warnings": warnings,
    }
    (destination / "processing_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    report_progress(100, "complete")
    return report
