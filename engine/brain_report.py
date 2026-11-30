from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

BRAIN_REPORT_VERSION = "1.0"


def build_brain_report(
    source_metadata: dict[str, Any],
    scenes: list[dict],
    transcript: list[dict],
    outputs: dict[str, str],
    quality: dict[str, Any],
    warnings: list[str],
    library_version: int = 1,
    creative_plan: dict[str, Any] | None = None,
    evidence_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    text = " ".join(str(row.get("text", "")) for row in transcript)
    return {
        "schema_version": BRAIN_REPORT_VERSION,
        "project": "JAMRIG Project",
        "source_metadata": source_metadata,
        "content_category": [],
        "language": ["Arabic"] if any("\u0600" <= char <= "\u06ff" for char in text) else ["Unknown"],
        "audience": ["general"],
        "content_understanding": {
            "transcript_segments": len(transcript),
            "scene_count": len(scenes),
            "summary": "Evidence-based report; AI claims must be supported by transcript or scene evidence.",
        },
        "important_moments": [
            {"start": item.get("start"), "end": item.get("end"), "visual": item.get("visual", {})}
            for item in scenes
            if item.get("visual", {}).get("source") == "vision_model"
        ][:20],
        "creative_strategy": {
            "principles": ["preserve meaning", "avoid invented claims", "review AI decisions before publishing"],
            "library_version": library_version,
        },
        "outputs": {name: {"path": path, "status": "completed"} for name, path in outputs.items()},
        "creative_director": creative_plan or {"status": "not_run"},
        "evidence": evidence_summary or {"status": "not_available"},
        "quality_control": quality,
        "recommendations": ["Review vertical framing before publication", "Review captions for Arabic RTL presentation"],
        "warnings": warnings,
    }


def write_brain_report(report: dict[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    json_path = destination / "Jamrig_Brain_Report.json"
    html_path = destination / "Jamrig_Brain_Report.html"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    rows = []
    for name, item in report.get("outputs", {}).items():
        rows.append(f"<tr><td>{html.escape(name)}</td><td>{html.escape(str(item.get('status')))}</td><td>{html.escape(str(item.get('path')))}</td></tr>")
    evidence = report.get("evidence") if isinstance(report.get("evidence"), dict) else {}
    evidence_section = (
        "<section><h2>Evidence Graph</h2><p>" + html.escape(str(evidence.get("summary", ""))) + "</p>"
        + (f'<p><a href="{html.escape(str(evidence.get("html_path")), quote=True)}">Open Evidence Lab</a></p>' if evidence.get("html_path") else "")
        + "</section>"
    )
    html_doc = """<!doctype html><html lang=\"ar\" dir=\"rtl\"><meta charset=\"utf-8\"><title>Jamrig Brain Report</title><body><h1>Jamrig Brain Report</h1><p>Schema version: %s</p>%s<table border=\"1\"><tr><th>Output</th><th>Status</th><th>Path</th></tr>%s</table><pre>%s</pre></body></html>""" % (html.escape(str(report.get("schema_version"))), evidence_section, "".join(rows), html.escape(json.dumps(report, ensure_ascii=False, indent=2)))
    html_path.write_text(html_doc, encoding="utf-8")
    return json_path, html_path
