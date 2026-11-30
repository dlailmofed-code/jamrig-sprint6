from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

EVIDENCE_KINDS = {"transcript", "scene", "frame", "audio", "manual"}


def _stable_hash(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _time(value: Any, field_name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ValueError(f"{field_name} must be a finite number or None")
    if float(value) < 0:
        raise ValueError(f"{field_name} must not be negative")
    return float(value)


@dataclass(frozen=True)
class EvidenceRef:
    ref_id: str
    kind: str
    start: float | None = None
    end: float | None = None
    excerpt: str = ""
    confidence: float = 0.0
    source_hash: str = ""

    def validate(self) -> None:
        if not self.ref_id.strip():
            raise ValueError("evidence ref_id must not be empty")
        if self.kind not in EVIDENCE_KINDS:
            raise ValueError(f"unsupported evidence kind: {self.kind}")
        start, end = _time(self.start, "start"), _time(self.end, "end")
        if start is not None and end is not None and end <= start:
            raise ValueError("evidence time range must have end > start")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0 <= float(self.confidence) <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if len(self.excerpt) > 2000:
            raise ValueError("evidence excerpt exceeds 2000 characters")


@dataclass
class EvidenceGraph:
    media: dict[str, Any] = field(default_factory=dict)
    transcript_segments: list[dict[str, Any]] = field(default_factory=list)
    speakers: list[dict[str, Any]] = field(default_factory=list)
    scenes: list[dict[str, Any]] = field(default_factory=list)
    audio_events: list[dict[str, Any]] = field(default_factory=list)
    visual_text: list[dict[str, Any]] = field(default_factory=list)
    topics: list[dict[str, Any]] = field(default_factory=list)
    claims: list[dict[str, Any]] = field(default_factory=list)
    constraints: list[dict[str, Any]] = field(default_factory=list)
    transcript_hash: str = ""
    scene_hash: str = ""
    graph_hash: str = ""
    schema_version: int = 1

    def validate(self) -> None:
        if self.schema_version != 1:
            raise ValueError("unsupported EvidenceGraph schema_version")
        for name, digest in (("transcript_hash", self.transcript_hash), ("scene_hash", self.scene_hash), ("graph_hash", self.graph_hash)):
            if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        seen: set[str] = set()
        for collection_name in ("transcript_segments", "scenes", "speakers", "audio_events", "visual_text", "topics", "claims", "constraints"):
            rows = getattr(self, collection_name)
            if not isinstance(rows, list):
                raise ValueError(f"{collection_name} must be an array")
            for index, row in enumerate(rows):
                if not isinstance(row, dict):
                    raise ValueError(f"{collection_name}[{index}] must be an object")
                ref_id = row.get("ref_id")
                if collection_name in {"transcript_segments", "scenes", "audio_events", "visual_text", "topics", "claims"}:
                    if not isinstance(ref_id, str) or not ref_id:
                        raise ValueError(f"{collection_name}[{index}] is missing ref_id")
                    if ref_id in seen:
                        raise ValueError(f"duplicate evidence ref_id: {ref_id}")
                    seen.add(ref_id)
                start, end = _time(row.get("start"), f"{collection_name}[{index}].start"), _time(row.get("end"), f"{collection_name}[{index}].end")
                if start is not None and end is not None and end <= start:
                    raise ValueError(f"{collection_name}[{index}] has invalid time bounds")
                confidence = row.get("confidence")
                if confidence is not None and (isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= float(confidence) <= 1):
                    raise ValueError(f"{collection_name}[{index}].confidence must be between 0 and 1")
                expected_hash = self.transcript_hash if collection_name == "transcript_segments" else self.scene_hash if collection_name == "scenes" else None
                if expected_hash and row.get("source_hash") != expected_hash:
                    raise ValueError(f"{collection_name}[{index}] source_hash does not match graph fingerprint")
        if self.graph_hash != _graph_hash(self):
            raise ValueError("graph_hash does not match the Evidence Graph contents")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return asdict(self)

    def references(self, ref_ids: Iterable[str]) -> list[EvidenceRef]:
        wanted = set(ref_ids)
        result = []
        for kind, rows in (("transcript", self.transcript_segments), ("scene", self.scenes), ("audio", self.audio_events), ("frame", self.visual_text), ("manual", self.topics + self.claims + self.constraints)):
            for row in rows:
                if row.get("ref_id") in wanted:
                    result.append(EvidenceRef(
                        ref_id=row["ref_id"], kind=kind, start=row.get("start"), end=row.get("end"),
                        excerpt=str(row.get("text") or row.get("summary") or row.get("excerpt") or "")[:2000],
                        confidence=float(row.get("confidence", 0.0) or 0.0), source_hash=str(row.get("source_hash", self.graph_hash)),
                    ))
        return result

    def refs_for_range(self, start: float, end: float) -> list[str]:
        start, end = float(start), float(end)
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            raise ValueError("requested evidence range must be finite with end > start")
        matches = []
        for rows in (self.transcript_segments, self.scenes, self.audio_events, self.visual_text):
            for row in rows:
                row_start, row_end = row.get("start"), row.get("end")
                if isinstance(row_start, (int, float)) and isinstance(row_end, (int, float)) and max(start, row_start) < min(end, row_end):
                    matches.append((float(row_start), row.get("ref_id", "")))
        return [ref_id for _, ref_id in sorted(matches) if ref_id]

    def refs_are_current(
        self,
        refs: Iterable[EvidenceRef | dict[str, Any]],
        current_transcript_hash: str,
        current_scene_hash: str | None = None,
        current_graph_hash: str | None = None,
    ) -> bool:
        fingerprints = {
            "transcript": current_transcript_hash,
            "scene": current_scene_hash,
            "audio": current_graph_hash,
            "frame": current_graph_hash,
            "manual": current_graph_hash,
        }
        for item in refs:
            if isinstance(item, EvidenceRef):
                kind, source_hash = item.kind, item.source_hash
            else:
                kind, source_hash = item.get("kind"), item.get("source_hash")
            expected = fingerprints.get(kind)
            if not expected or source_hash != expected:
                return False
        return True


def build_evidence_graph(
    media: dict[str, Any], transcript_segments: list[dict[str, Any]] | None = None,
    scenes: list[dict[str, Any]] | None = None, *, speakers: list[dict[str, Any]] | None = None,
    audio_events: list[dict[str, Any]] | None = None,
) -> EvidenceGraph:
    raw_transcript = transcript_segments or []
    transcript_hash = _stable_hash(raw_transcript)
    raw_scenes = scenes or []
    scene_hash = _stable_hash(raw_scenes)
    transcript_rows = []
    for index, row in enumerate(raw_transcript):
        if not isinstance(row, dict):
            continue
        start, end = _time(row.get("start"), "transcript.start"), _time(row.get("end"), "transcript.end")
        if start is not None and end is not None and end <= start:
            raise ValueError(f"transcript segment {index} has invalid time bounds")
        transcript_rows.append({
            **row, "ref_id": str(row.get("ref_id") or f"transcript:{transcript_hash[:12]}:{index:06d}"),
            "start": start, "end": end, "text": str(row.get("text", "")),
            "confidence": float(row.get("confidence", row.get("avg_logprob_confidence", 0.0)) or 0.0),
            "source_hash": transcript_hash,
        })
    scene_rows = []
    for index, row in enumerate(scenes or []):
        if not isinstance(row, dict):
            continue
        visual = row.get("visual") if isinstance(row.get("visual"), dict) else {}
        scene_rows.append({
            **row, "ref_id": str(row.get("ref_id") or f"scene:{scene_hash[:12]}:{row.get('index', index)}"),
            "start": _time(row.get("start"), "scene.start"), "end": _time(row.get("end"), "scene.end"),
            "summary": str(visual.get("summary", row.get("summary", ""))),
            "source": str(visual.get("source", "scene_detector")),
            "confidence": float(visual.get("confidence", row.get("confidence", 0.0)) or 0.0),
            "frame_path": row.get("frame_path"), "source_hash": scene_hash,
        })
    graph = EvidenceGraph(
        media=dict(media), transcript_segments=transcript_rows,
        speakers=[dict(item) for item in (speakers or []) if isinstance(item, dict)],
        scenes=scene_rows,
        audio_events=[dict(item) for item in (audio_events or []) if isinstance(item, dict)],
        transcript_hash=transcript_hash, scene_hash=scene_hash,
    )
    graph.graph_hash = _graph_hash(graph)
    graph.validate()
    return graph


def _graph_hash(graph: EvidenceGraph) -> str:
    return _stable_hash({
        "schema_version": graph.schema_version,
        "media": graph.media,
        "transcript_hash": graph.transcript_hash,
        "scene_hash": graph.scene_hash,
        "transcript_segments": graph.transcript_segments,
        "speakers": graph.speakers,
        "scenes": graph.scenes,
        "audio_events": graph.audio_events,
        "visual_text": graph.visual_text,
        "topics": graph.topics,
        "claims": graph.claims,
        "constraints": graph.constraints,
    })


def write_evidence_graph(graph: EvidenceGraph, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(graph.to_dict(), ensure_ascii=False, indent=2)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(payload, encoding="utf-8")
    temporary.replace(target)
    return target


def write_evidence_html(graph: EvidenceGraph, path: str | Path) -> Path:
    """Write a self-contained review page with escaped source content and timestamps."""
    import html

    graph.validate()
    rows: list[tuple[float, str, str, str, float, str]] = []
    collections = (
        ("Transcript", graph.transcript_segments), ("Scene", graph.scenes),
        ("Speaker", graph.speakers), ("Audio event", graph.audio_events),
        ("Visual text", graph.visual_text), ("Topic", graph.topics),
        ("Claim", graph.claims), ("Constraint", graph.constraints),
    )
    for kind, records in collections:
        for item in records:
            start_value = item.get("start")
            end_value = item.get("end")
            start = float(start_value) if isinstance(start_value, (int, float)) else 0.0
            end = float(end_value) if isinstance(end_value, (int, float)) else start
            excerpt = str(item.get("text") or item.get("summary") or item.get("excerpt") or item.get("name") or item)
            confidence = float(item.get("confidence") or 0.0)
            rows.append((start, kind, str(item.get("ref_id") or item.get("speaker_id") or "—"), f"{start:.3f}–{end:.3f}" if end > start else "—", confidence, excerpt))
    rows.sort(key=lambda item: (item[0], item[1], item[2]))
    table_rows = "".join(
        "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in (
            kind, ref_id, timestamp, f"{confidence:.2f}", excerpt,
        )) + "</tr>"
        for _start, kind, ref_id, timestamp, confidence, excerpt in rows
    )
    document = f'''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>JAMRIG — مختبر الأدلة</title>
<style>body{{font:16px/1.6 system-ui,sans-serif;margin:2rem auto;padding:0 1rem;max-width:1100px;background:#111827;color:#f9fafb}}h1{{color:#67e8f9}}.meta{{color:#cbd5e1;overflow-wrap:anywhere}}table{{width:100%;border-collapse:collapse;margin-top:1.5rem}}th,td{{border:1px solid #475569;padding:.65rem;text-align:right;vertical-align:top}}th{{background:#1e293b;position:sticky;top:0}}tr:nth-child(even){{background:#1f2937}}td:nth-child(2){{font:12px ui-monospace,monospace;direction:ltr;text-align:left}}td:nth-child(5){{min-width:18rem}}</style></head>
<body><h1>مختبر الأدلة — Evidence Lab</h1><p>هذه المراجع تسجل المصدر والتوقيت؛ لا تعني أن اقتراحًا إبداعيًا قد تمت الموافقة عليه.</p>
<p class="meta">بصمة الرسم: {html.escape(graph.graph_hash)} · بصمة التفريغ: {html.escape(graph.transcript_hash)} · بصمة المشاهد: {html.escape(graph.scene_hash)} · مقاطع: {len(graph.transcript_segments)} · مشاهد: {len(graph.scenes)}</p>
<table><thead><tr><th>النوع</th><th>مرجع الدليل</th><th>الزمن (ث)</th><th>الثقة</th><th>النص/الملخص</th></tr></thead><tbody>{table_rows}</tbody></table></body></html>'''
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(document, encoding="utf-8")
    temporary.replace(target)
    return target


def read_evidence_graph(path: str | Path) -> EvidenceGraph:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    graph = EvidenceGraph(**payload)
    graph.validate()
    return graph


def attach_plan_evidence_refs(plan: dict[str, Any], graph: EvidenceGraph) -> dict[str, Any]:
    """Attach temporally overlapping evidence IDs; this is traceability, not an AI endorsement."""
    output_plans = plan.get("output_plans")
    if isinstance(output_plans, dict):
        for output in output_plans.values():
            if isinstance(output, dict) and isinstance(output.get("start"), (int, float)) and isinstance(output.get("end"), (int, float)):
                output["evidence_refs"] = graph.refs_for_range(output["start"], output["end"])
                output["evidence_hash"] = graph.graph_hash
    outputs = plan.get("outputs")
    if isinstance(outputs, dict):
        for output in outputs.values():
            if isinstance(output, dict) and isinstance(output.get("start"), (int, float)) and isinstance(output.get("end"), (int, float)):
                output["evidence_refs"] = graph.refs_for_range(output["start"], output["end"])
                output["evidence_hash"] = graph.graph_hash
    plan["evidence_hash"] = graph.graph_hash
    return plan


def plan_evidence_is_current(plan: dict[str, Any], graph: EvidenceGraph) -> bool:
    """Return false for changed transcript fingerprints or references not in this graph."""
    valid_ids = {
        row["ref_id"]
        for collection in (graph.transcript_segments, graph.scenes, graph.audio_events, graph.visual_text, graph.topics, graph.claims)
        for row in collection
        if isinstance(row.get("ref_id"), str)
    }
    if plan.get("evidence_hash") != graph.graph_hash:
        return False
    for key in ("output_plans", "outputs"):
        items = plan.get(key)
        if not isinstance(items, dict):
            continue
        for item in items.values():
            if not isinstance(item, dict) or "evidence_refs" not in item:
                continue
            if item.get("evidence_hash") != graph.graph_hash:
                return False
            refs = item.get("evidence_refs")
            if not isinstance(refs, list) or any(ref not in valid_ids for ref in refs):
                return False
    return True
