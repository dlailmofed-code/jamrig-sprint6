from __future__ import annotations

import json

import pytest

from core.evidence import (
    EvidenceGraph,
    EvidenceRef,
    attach_plan_evidence_refs,
    build_evidence_graph,
    plan_evidence_is_current,
    read_evidence_graph,
    write_evidence_graph,
    write_evidence_html,
)


def sample_graph(transcript_text="مرحبا بالعالم"):
    return build_evidence_graph(
        {"path": "source.mp4", "duration_seconds": 10.0},
        [{"start": 1.0, "end": 2.0, "text": transcript_text}],
        [{"index": 3, "start": 1.5, "end": 3.0, "frame_path": "frame.jpg", "visual": {"source": "vision_model", "summary": "لقطة تجريبية", "confidence": 0.9}}],
    )


def test_graph_creates_stable_typed_refs_with_timing_and_hash():
    graph = sample_graph()
    assert graph.transcript_hash and len(graph.transcript_hash) == 64
    assert graph.transcript_segments[0]["ref_id"].startswith("transcript:" + graph.transcript_hash[:12])
    assert graph.scenes[0]["ref_id"].startswith("scene:" + graph.scene_hash[:12])
    assert graph.refs_for_range(1.75, 2.5) == [graph.transcript_segments[0]["ref_id"], graph.scenes[0]["ref_id"]]
    assert graph.references([graph.transcript_segments[0]["ref_id"]])[0].kind == "transcript"


def test_reference_freshness_uses_each_evidence_source_fingerprint():
    graph = sample_graph()
    refs = graph.references([
        graph.transcript_segments[0]["ref_id"], graph.scenes[0]["ref_id"],
    ])
    assert graph.refs_are_current(refs, graph.transcript_hash, graph.scene_hash, graph.graph_hash)
    assert not graph.refs_are_current(refs, graph.transcript_hash, "0" * 64, graph.graph_hash)


def test_transcript_changes_invalidate_ids_and_plan_hash():
    first, changed = sample_graph(), sample_graph("نص مختلف")
    assert first.transcript_hash != changed.transcript_hash
    plan = {"output_plans": {"promo": {"start": 1.0, "end": 2.0}}}
    attach_plan_evidence_refs(plan, first)
    assert plan_evidence_is_current(plan, first)
    assert not plan_evidence_is_current(plan, changed)
    assert plan["output_plans"]["promo"]["evidence_refs"]


def test_scene_changes_invalidate_graph_and_attached_plan():
    original = sample_graph()
    updated_scene = build_evidence_graph(
        {"path": "source.mp4", "duration_seconds": 10.0},
        [{"start": 1.0, "end": 2.0, "text": "مرحبا بالعالم"}],
        [{"index": 3, "start": 1.5, "end": 3.0, "frame_path": "frame.jpg", "visual": {"source": "vision_model", "summary": "تفسير بصري مختلف", "confidence": 0.9}}],
    )
    assert original.transcript_hash == updated_scene.transcript_hash
    assert original.scene_hash != updated_scene.scene_hash
    assert original.graph_hash != updated_scene.graph_hash
    plan = {"output_plans": {"promo": {"start": 1.0, "end": 2.0}}}
    attach_plan_evidence_refs(plan, original)
    assert not plan_evidence_is_current(plan, updated_scene)


def test_plan_with_unknown_evidence_ref_is_not_current():
    graph = sample_graph()
    plan = {"evidence_hash": graph.transcript_hash, "outputs": {"x": {"evidence_refs": ["unknown"], "evidence_hash": graph.transcript_hash}}}
    assert not plan_evidence_is_current(plan, graph)


def test_evidence_graph_rejects_invalid_confidence_time_and_duplicate_ids():
    with pytest.raises(ValueError, match="confidence"):
        EvidenceRef("transcript:1", "transcript", 0, 1, confidence=1.5).validate()
    with pytest.raises(ValueError, match="invalid time bounds"):
        build_evidence_graph({}, [{"start": 2, "end": 1, "text": "bad"}])
    duplicate = sample_graph()
    duplicate.scenes[0]["ref_id"] = duplicate.transcript_segments[0]["ref_id"]
    with pytest.raises(ValueError, match="duplicate"):
        duplicate.validate()


def test_graph_json_roundtrip_and_html_escapes_untrusted_source_text(tmp_path):
    graph = build_evidence_graph({}, [{"start": 0, "end": 1, "text": "<script>alert(1)</script>"}])
    json_path = write_evidence_graph(graph, tmp_path / "evidence.json")
    html_path = write_evidence_html(graph, tmp_path / "Evidence_Lab.html")
    assert read_evidence_graph(json_path).transcript_hash == graph.transcript_hash
    page = html_path.read_text(encoding="utf-8")
    assert "&lt;script&gt;" in page
    assert "<script>alert(1)</script>" not in page
    assert "مختبر الأدلة" in page


def test_read_rejects_graph_with_tampered_scene_content(tmp_path):
    graph = sample_graph()
    path = write_evidence_graph(graph, tmp_path / "evidence.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["scenes"][0]["summary"] = "changed without fingerprint update"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="graph_hash"):
        read_evidence_graph(path)


def test_evidence_schemas_are_valid_json_and_declare_expected_contracts():
    root = __import__("pathlib").Path(__file__).resolve().parents[1] / "schemas"
    evidence = json.loads((root / "evidence.schema.json").read_text(encoding="utf-8"))
    transcript = json.loads((root / "transcript.schema.json").read_text(encoding="utf-8"))
    scenes = json.loads((root / "scene.schema.json").read_text(encoding="utf-8"))
    assert "transcript_hash" in evidence["required"]
    assert "segments" in transcript["properties"]
    assert scenes["type"] == "array"
