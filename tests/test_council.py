from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.council import (
    AgentProposal,
    CouncilValidationError,
    convene_council,
    final_render_blockers,
    review_decision,
    write_council_report,
)
from core.evidence import build_evidence_graph


@pytest.fixture
def graph():
    return build_evidence_graph(
        {"path": "sample.mp4", "duration_seconds": 10},
        [{"start": 1.0, "end": 2.0, "text": "النتيجة كانت فوزًا"}],
        [{"index": 0, "start": 1.0, "end": 3.0, "visual": {"summary": "لقطة لعب"}}],
    )


def proposal(graph, proposal_id="hook-a", *, role="Hook Writer", area="title", payload=None,
             refs=None, confidence=0.8, risk_flags=None):
    return AgentProposal(
        proposal_id=proposal_id,
        role=role,
        area=area,
        title=f"Proposal {proposal_id}",
        payload=payload if payload is not None else {"title": "لقطة الفوز"},
        evidence_refs=refs if refs is not None else [graph.transcript_segments[0]["ref_id"]],
        evidence_hash=graph.graph_hash,
        confidence=confidence,
        risk_flags=risk_flags or [],
    )


def test_council_records_proposals_and_creates_reviewable_decision(graph):
    report = convene_council([proposal(graph)], graph, project_id="project-1")
    assert report.schema_version == 1
    assert report.project_id == "project-1"
    assert report.decisions[0].status == "needs_review"  # title is a critical area
    assert report.decisions[0].approval_required is True
    assert report.decisions[0].approved_by_user is False
    assert final_render_blockers(report) == [report.decisions[0].decision_id]


def test_conflicting_roles_create_a_debate_and_require_human_resolution(graph):
    items = [
        proposal(graph, "hook-a", role="Hook Writer", payload={"title": "الفوز الكبير"}),
        proposal(graph, "story-b", role="Story Editor", payload={"title": "كيف حدث الفوز"}, confidence=0.9),
    ]
    report = convene_council(items, graph)
    assert len(report.debates) == 1
    assert report.debates[0].area == "title"
    assert report.debates[0].proposal_ids == ["hook-a", "story-b"]
    assert report.decisions[0].status == "contested"
    assert report.decisions[0].selected_proposal == "story-b"
    assert final_render_blockers(report)


def test_human_approval_is_explicit_and_unblocks_critical_decision(graph):
    report = convene_council([proposal(graph)], graph)
    decision = report.decisions[0]
    approved = review_decision(
        report, decision.decision_id, approved=True, reviewed_by="editor",
        note="Reviewed source context", graph=graph,
    )
    assert approved.status == "approved"
    assert approved.approved_by_user is True
    assert approved.reviewed_by == "editor"
    assert final_render_blockers(report) == []


def test_missing_evidence_blocks_and_cannot_be_approved(graph):
    report = convene_council([proposal(graph, refs=[])], graph)
    decision = report.decisions[0]
    assert decision.status == "blocked"
    with pytest.raises(CouncilValidationError, match="cannot be reviewed"):
        review_decision(report, decision.decision_id, approved=True, reviewed_by="editor", graph=graph)


def test_stale_or_unknown_evidence_and_duplicate_proposals_are_rejected(graph):
    stale = proposal(graph)
    stale.evidence_hash = "0" * 64
    with pytest.raises(CouncilValidationError, match="stale"):
        convene_council([stale], graph)
    unknown = proposal(graph, refs=["not-in-graph"])
    with pytest.raises(CouncilValidationError, match="not present"):
        convene_council([unknown], graph)
    duplicate = proposal(graph)
    with pytest.raises(CouncilValidationError, match="duplicate"):
        convene_council([duplicate, duplicate], graph)


def test_report_is_written_atomically_as_json_with_expected_contract(tmp_path, graph):
    report = convene_council([proposal(graph)], graph)
    target = write_council_report(report, tmp_path / "council_report.json")
    payload = json.loads(target.read_text(encoding="utf-8"))
    schema_path = Path(__file__).resolve().parents[1] / "schemas" / "council.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert payload["evidence_hash"] == graph.graph_hash
    assert payload["decisions"][0]["status"] == "needs_review"
    assert schema["properties"]["decisions"]["type"] == "array"
    assert not list(tmp_path.glob("*.tmp"))


def test_noncritical_evidence_backed_low_risk_proposal_does_not_need_approval(graph):
    report = convene_council([
        proposal(graph, area="visual_style", payload={"palette": "neutral"}),
    ], graph)
    decision = report.decisions[0]
    assert decision.status == "supported"
    assert decision.approval_required is False
    assert final_render_blockers(report) == []
