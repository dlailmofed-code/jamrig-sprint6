from __future__ import annotations

import json

import pytest

from core.council import CouncilValidationError
from core.evidence import build_evidence_graph
from engine.council import DEFAULT_COUNCIL_ROLES, generate_council_report
from engine.local_models import LocalOnlyError


class FakeClient:
    def __init__(self, *, unknown_ref=False):
        self.calls = []
        self.unknown_ref = unknown_ref

    def chat(self, model, messages, **kwargs):
        self.calls.append((model, messages, kwargs))
        user = json.loads(messages[1]["content"])
        refs = ["not-real"] if self.unknown_ref else [user["evidence"][0]["ref_id"]]
        return json.dumps({
            "area": "title",
            "title": f"Idea {len(self.calls)}",
            "payload": {"title": f"candidate-{len(self.calls)}"},
            "evidence_refs": refs,
            "confidence": 0.75,
            "risk_flags": [],
        })


@pytest.fixture
def graph():
    return build_evidence_graph({}, [{"start": 0, "end": 1, "text": "نتيجة واضحة"}])


def test_council_roles_run_sequentially_with_schema_and_stale_approval_never_implied(graph):
    client = FakeClient()
    report = generate_council_report(graph, project_id="p1", client=client)
    assert [item.role for item in report.proposals] == list(DEFAULT_COUNCIL_ROLES)
    assert len(client.calls) == len(DEFAULT_COUNCIL_ROLES)
    assert all(call[2]["json_schema"]["required"] for call in client.calls)
    assert report.evidence_hash == graph.graph_hash
    assert report.decisions[0].status == "contested"
    assert report.decisions[0].approved_by_user is False


def test_council_rejects_unknown_model_evidence_and_duplicate_role_selection(graph):
    with pytest.raises(LocalOnlyError):
        generate_council_report(graph, model="deepseek-r1:8b-cloud", client=FakeClient())
    with pytest.raises(CouncilValidationError, match="unknown evidence"):
        generate_council_report(graph, roles=["Hook Writer"], client=FakeClient(unknown_ref=True))
    with pytest.raises(CouncilValidationError, match="duplicates"):
        generate_council_report(graph, roles=["Hook Writer", "Hook Writer"], client=FakeClient())
