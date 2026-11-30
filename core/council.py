from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal

from core.evidence import EvidenceGraph

DecisionStatus = Literal[
    "proposed", "supported", "contested", "approved", "rejected", "needs_review", "blocked"
]

COUNCIL_ROLES = {
    "Media Analyst", "Transcription Specialist", "Speaker & Audio Specialist", "Vision Analyst",
    "Context Editor", "Audience Strategist", "Platform Strategist", "Hook Writer", "Story Editor",
    "Caption Designer", "Audio Director", "Visual Director", "Cover Designer", "SEO Editor",
    "Skeptic / Fact Checker", "Technical Director", "Quality Director", "Executive Producer",
}
CRITICAL_AREAS = {"cut", "claim", "title", "publish", "financial", "medical"}
VALID_STATUSES = {"proposed", "supported", "contested", "approved", "rejected", "needs_review", "blocked"}


class CouncilValidationError(ValueError):
    """A council record is malformed, stale, or unsupported by current evidence."""


@dataclass
class AgentProposal:
    proposal_id: str
    role: str
    area: str
    title: str
    payload: dict[str, Any]
    evidence_refs: list[str] = field(default_factory=list)
    evidence_hash: str = ""
    confidence: float = 0.0
    risk_flags: list[str] = field(default_factory=list)
    status: DecisionStatus = "proposed"


@dataclass
class Debate:
    debate_id: str
    area: str
    proposal_ids: list[str]
    arguments_for: list[str] = field(default_factory=list)
    arguments_against: list[str] = field(default_factory=list)
    unresolved_questions: list[str] = field(default_factory=list)
    resolution: str | None = None


@dataclass
class CreativeDecision:
    decision_id: str
    area: str
    value: dict[str, Any]
    selected_proposal: str | None
    evidence_refs: list[str]
    confidence: float
    approval_required: bool
    critical: bool
    status: DecisionStatus
    approved_by_user: bool = False
    reviewed_by: str | None = None
    review_note: str | None = None


@dataclass
class CouncilReport:
    schema_version: int
    project_id: str | None
    evidence_hash: str
    proposals: list[AgentProposal]
    debates: list[Debate]
    decisions: list[CreativeDecision]

    def to_dict(self) -> dict[str, Any]:
        validate_report(self)
        return asdict(self)


def _digest(value: Any) -> str:
    content = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _ensure_text(value: Any, name: str, limit: int, *, required: bool = True) -> str:
    if not isinstance(value, str) or len(value.strip()) > limit or (required and not value.strip()):
        raise CouncilValidationError(f"{name} must be non-empty text up to {limit} characters")
    return value.strip()


def validate_proposal(proposal: AgentProposal, graph: EvidenceGraph) -> None:
    if not isinstance(proposal, AgentProposal):
        raise CouncilValidationError("proposal must be an AgentProposal")
    _ensure_text(proposal.proposal_id, "proposal_id", 120)
    if proposal.role not in COUNCIL_ROLES:
        raise CouncilValidationError(f"unsupported council role: {proposal.role}")
    _ensure_text(proposal.area, "area", 80)
    _ensure_text(proposal.title, "title", 240)
    if not isinstance(proposal.payload, dict):
        raise CouncilValidationError("proposal payload must be an object")
    if isinstance(proposal.confidence, bool) or not isinstance(proposal.confidence, (int, float)) or not math.isfinite(float(proposal.confidence)) or not 0 <= float(proposal.confidence) <= 1:
        raise CouncilValidationError("proposal confidence must be finite and between 0 and 1")
    if not isinstance(proposal.risk_flags, list) or any(not isinstance(item, str) or not item.strip() for item in proposal.risk_flags):
        raise CouncilValidationError("risk_flags must be a list of non-empty strings")
    if proposal.status not in VALID_STATUSES:
        raise CouncilValidationError("proposal status is invalid")
    if proposal.evidence_hash != graph.graph_hash:
        raise CouncilValidationError("proposal evidence_hash is stale")
    valid_ids = _evidence_ids(graph)
    if (
        not isinstance(proposal.evidence_refs, list)
        or any(not isinstance(ref, str) for ref in proposal.evidence_refs)
        or len(set(proposal.evidence_refs)) != len(proposal.evidence_refs)
        or any(ref not in valid_ids for ref in proposal.evidence_refs)
    ):
        raise CouncilValidationError("proposal contains evidence_refs not present in the current graph")
    try:
        json.dumps(proposal.payload, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise CouncilValidationError("proposal payload must be finite JSON data") from exc


def _evidence_ids(graph: EvidenceGraph) -> set[str]:
    return {
        str(row["ref_id"])
        for collection in (graph.transcript_segments, graph.scenes, graph.audio_events, graph.visual_text, graph.topics, graph.claims)
        for row in collection
        if isinstance(row.get("ref_id"), str)
    }


def _payload_key(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _stable_id(prefix: str, value: Any) -> str:
    return f"{prefix}:{_digest(value)[:16]}"


def convene_council(
    proposals: Iterable[AgentProposal], graph: EvidenceGraph, *, project_id: str | None = None,
) -> CouncilReport:
    """Validate role proposals, record disagreements, and reconcile without rendering or auto-approval."""
    graph.validate()
    items = list(proposals)
    if not items:
        raise CouncilValidationError("council requires at least one proposal")
    seen: set[str] = set()
    for proposal in items:
        validate_proposal(proposal, graph)
        if proposal.proposal_id in seen:
            raise CouncilValidationError(f"duplicate proposal_id: {proposal.proposal_id}")
        seen.add(proposal.proposal_id)

    by_area: dict[str, list[AgentProposal]] = {}
    for proposal in items:
        by_area.setdefault(proposal.area, []).append(proposal)

    debates: list[Debate] = []
    decisions: list[CreativeDecision] = []
    for area, candidates in sorted(by_area.items()):
        distinct = {_payload_key(item.payload) for item in candidates}
        disagreement = len(distinct) > 1
        ordered = sorted(
            candidates,
            key=lambda item: (
                -float(item.confidence), -len(item.evidence_refs), len(item.risk_flags), item.proposal_id,
            ),
        )
        selected = ordered[0]
        if disagreement:
            debate_id = _stable_id("debate", {"area": area, "proposals": sorted(item.proposal_id for item in candidates)})
            debates.append(Debate(
                debate_id=debate_id,
                area=area,
                proposal_ids=sorted(item.proposal_id for item in candidates),
                arguments_for=[f"{item.role}: {item.title}" for item in ordered],
                arguments_against=[f"{item.role} proposes a different payload" for item in ordered[1:]],
                unresolved_questions=["Human review is required to resolve materially different proposals."],
                resolution=f"Provisional selection: {selected.proposal_id} (highest confidence, then evidence count, then fewer risk flags).",
            ))
        refs = list(dict.fromkeys(ref for item in candidates for ref in item.evidence_refs))
        risk_flags = sorted({flag for item in candidates for flag in item.risk_flags})
        missing_evidence = not refs
        critical = area.casefold() in CRITICAL_AREAS
        requires_approval = critical or disagreement or bool(risk_flags) or missing_evidence
        status: DecisionStatus
        if missing_evidence:
            status = "blocked"
        elif requires_approval:
            status = "needs_review" if not disagreement else "contested"
        else:
            status = "supported"
        decision_id = _stable_id("decision", {"area": area, "proposals": sorted(item.proposal_id for item in candidates)})
        decisions.append(CreativeDecision(
            decision_id=decision_id,
            area=area,
            value=dict(selected.payload),
            selected_proposal=selected.proposal_id,
            evidence_refs=refs,
            confidence=float(selected.confidence),
            approval_required=requires_approval,
            critical=critical,
            status=status,
        ))
    report = CouncilReport(1, project_id, graph.graph_hash, items, debates, decisions)
    validate_report(report, graph=graph)
    return report


def review_decision(
    report: CouncilReport, decision_id: str, *, approved: bool, reviewed_by: str,
    note: str | None = None, graph: EvidenceGraph | None = None,
) -> CreativeDecision:
    """Apply an explicit human review. Approval is impossible for blocked or unsupported decisions."""
    if not isinstance(approved, bool):
        raise CouncilValidationError("approved must be a boolean")
    reviewer = _ensure_text(reviewed_by, "reviewed_by", 120)
    if note is not None:
        note = _ensure_text(note, "review note", 1000, required=False)
    if graph is not None:
        graph.validate()
        if report.evidence_hash != graph.graph_hash:
            raise CouncilValidationError("council report evidence_hash is stale")
    validate_report(report, graph=graph)
    decision = next((item for item in report.decisions if item.decision_id == decision_id), None)
    if decision is None:
        raise CouncilValidationError("decision_id was not found")
    if decision.status in {"blocked", "rejected", "approved"}:
        raise CouncilValidationError(f"decision cannot be reviewed from status {decision.status}")
    if approved:
        if not decision.evidence_refs:
            raise CouncilValidationError("a decision without evidence cannot be approved")
        if graph is not None and any(ref not in _evidence_ids(graph) for ref in decision.evidence_refs):
            raise CouncilValidationError("decision evidence references are stale")
        decision.status = "approved"
        decision.approved_by_user = True
    else:
        decision.status = "rejected"
        decision.approved_by_user = False
    decision.reviewed_by = reviewer
    decision.review_note = note
    validate_report(report, graph=graph)
    return decision


def final_render_blockers(report: CouncilReport) -> list[str]:
    """Return critical decisions that prevent final rendering; draft workflows may still proceed."""
    return [
        item.decision_id
        for item in report.decisions
        if item.critical and item.status != "approved"
    ]


def validate_report(report: CouncilReport, *, graph: EvidenceGraph | None = None) -> None:
    if report.schema_version != 1:
        raise CouncilValidationError("unsupported council schema_version")
    if len(report.evidence_hash) != 64 or any(char not in "0123456789abcdef" for char in report.evidence_hash):
        raise CouncilValidationError("evidence_hash must be a lowercase SHA-256 digest")
    if graph is not None and graph.graph_hash != report.evidence_hash:
        raise CouncilValidationError("council report evidence_hash is stale")
    proposal_ids = {item.proposal_id for item in report.proposals}
    if len(proposal_ids) != len(report.proposals):
        raise CouncilValidationError("council report contains duplicate proposal IDs")
    if graph is not None:
        for item in report.proposals:
            validate_proposal(item, graph)
    for debate in report.debates:
        if not debate.proposal_ids or any(item not in proposal_ids for item in debate.proposal_ids):
            raise CouncilValidationError("debate references an unknown proposal")
    decision_ids: set[str] = set()
    valid_refs = _evidence_ids(graph) if graph is not None else None
    for decision in report.decisions:
        if decision.decision_id in decision_ids:
            raise CouncilValidationError("council report contains duplicate decision IDs")
        decision_ids.add(decision.decision_id)
        if decision.status not in VALID_STATUSES:
            raise CouncilValidationError("decision status is invalid")
        if not isinstance(decision.value, dict):
            raise CouncilValidationError("decision value must be an object")
        if isinstance(decision.confidence, bool) or not isinstance(decision.confidence, (int, float)) or not math.isfinite(float(decision.confidence)) or not 0 <= float(decision.confidence) <= 1:
            raise CouncilValidationError("decision confidence must be finite and between 0 and 1")
        if not isinstance(decision.approval_required, bool) or not isinstance(decision.critical, bool):
            raise CouncilValidationError("decision approval_required and critical must be booleans")
        if not isinstance(decision.evidence_refs, list) or any(not isinstance(ref, str) for ref in decision.evidence_refs) or len(set(decision.evidence_refs)) != len(decision.evidence_refs):
            raise CouncilValidationError("decision evidence_refs must contain unique strings")
        if valid_refs is not None and any(ref not in valid_refs for ref in decision.evidence_refs):
            raise CouncilValidationError("decision contains an evidence reference not present in the current graph")
        if decision.selected_proposal is not None and decision.selected_proposal not in proposal_ids:
            raise CouncilValidationError("decision selects an unknown proposal")
        if decision.status == "approved" and not decision.approved_by_user:
            raise CouncilValidationError("approved status requires an explicit user approval record")
        if decision.approved_by_user and (decision.status != "approved" or not decision.reviewed_by):
            raise CouncilValidationError("human approval must have approved status and a reviewer")


def write_council_report(report: CouncilReport, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)
    return target
