from copy import deepcopy

import pytest

from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.maintenance import GraphMaintainer
from lh_harness.historical_context.metrics import Metrics
from lh_harness.historical_context.retrieval import RoleAwareContextSelector
from lh_harness.historical_context.storage import FileStore


class MockLLM:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    async def __call__(self, purpose, payload):
        self.calls.append((purpose, payload))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def fragments(text, role="executor"):
    return {"fragments": [{"key": f"part{i}", "title": line[:30], "summary": line, "search_description": "SHA256 hash files independent evidence",
        "start_line": i, "end_line": i, "anchors": ["SHA256"], "task_tags": ["hash"], "reliability": "verified",
        **({"independent_evidence": line} if role == "auditor" else {})} for i, line in enumerate(text.splitlines(), 1)], "relations": []}


async def ingest(store, text, role, round_id, response=None):
    raw = store.archive.save(round_id, f"{role}_output.md", text)
    llm = MockLLM([response or fragments(text, role)])
    await GraphMaintainer(store, llm).ingest(role, round_id, raw)
    return llm


@pytest.mark.asyncio
async def test_multi_fragments_dedup_and_role_reliability(tmp_path):
    store = FileStore(tmp_path)
    text = "Ran SHA256.\nWrote hash.txt.\n"
    llm = await ingest(store, text, "executor", "round_001")
    await GraphMaintainer(store, llm).ingest("executor", "round_001", "raw/round_001/executor_output.md")
    assert len(llm.calls) == 1
    await ingest(store, "Independent hashlib comparison matches.\nFile verified independently.\n", "auditor", "round_001")
    await ingest(store, text, "executor", "round_002")
    state = store.snapshot()
    assert len([n for n in state["nodes"].values() if n["node_type"] == "execution_context"]) == 2
    assert len([n for n in state["nodes"].values() if n["node_type"] == "audit_context"]) == 2
    assert state["nodes"]["E001"]["metadata"]["reliability"] == "claimed"
    assert all(e["relation"] == "about" for e in state["edges"])
    assert state["nodes"]["E001"]["anchors"] == state["nodes"]["A001"]["anchors"]


@pytest.mark.asyncio
async def test_grounding_rejects_hallucination_and_preserves_raw(tmp_path):
    store = FileStore(tmp_path)
    ops = fragments("Ran SHA256.\n")
    ops["fragments"][0]["summary"] = "Imaginary deliverable verified."
    with pytest.raises(ValueError, match="ungrounded"):
        await ingest(store, "Ran SHA256.\n", "executor", "round_001", ops)
    assert not store.snapshot()["nodes"]
    assert (tmp_path / "raw/round_001/executor_output.md").read_text() == "Ran SHA256.\n"


@pytest.mark.asyncio
async def test_verified_direction_version_supersede_conflict(tmp_path):
    store = FileStore(tmp_path)
    await ingest(store, "Ran SHA256.\n", "executor", "round_001")
    text = "Independent hashlib check matches.\n"
    ops = fragments(text, "auditor")
    ops["relations"] = [{"source": "part1", "target": "E001", "relation": "verifies", "reason": "Independent comparison", "evidence_quote": text.strip()}]
    await ingest(store, text, "auditor", "round_001", ops)
    assert store.snapshot()["nodes"]["E001"]["metadata"]["reliability"] == "verified"
    assert store.snapshot()["nodes"]["E001"]["version"] == 2
    assert store.neighbors("E001", direction="incoming", relations={"verifies"})[0][0] == "A001"
    text = "Independent check found different SHA256 bytes.\n"
    ops = fragments(text, "auditor")
    ops["relations"] = [{"source": "part1", "target": "A001", "relation": "contradicts", "reason": "Different bytes", "evidence_quote": text.strip()}]
    await ingest(store, text, "auditor", "round_002", ops)
    assert store.snapshot()["nodes"]["A001"]["metadata"]["validity"] == "disputed"
    assert store.neighbors("A001", relations={"contradicts"})[0][0] == "A002"
    assert store.neighbors("A002", relations={"contradicts"})[0][0] == "A001"


def selected(key, level="summary"):
    return {"selected_nodes": [{"node_id": key, "read_level": level, "reason": "Required hash evidence"}], "raw_requests": []}


def selector(store, responses, **config):
    return RoleAwareContextSelector(store, MockLLM(responses), HistoricalContextConfig(**config), Metrics(store.root / "metrics.json"))


@pytest.mark.asyncio
@pytest.mark.parametrize("level", ["summary", "details", "raw", "full_raw"])
async def test_read_levels_cross_round_and_role_whitelist(tmp_path, level):
    store = FileStore(tmp_path)
    await ingest(store, "Computed SHA256 bytes.\nWrote final hash file.\n", "executor", "round_001")
    await ingest(store, "Independent SHA256 check matched.\n", "auditor", "round_002")
    query = {"queries": ["SHA256"], "max_hops": 1}
    sel = selector(store, [query, selected("A001", level)], manager_budget=3000)
    result = await sel.select("manager", "current contract", "old history " * 500, "round_003")
    assert "A001" in result and "E001" not in result
    sel = selector(store, [query, selected("E001", level)], auditor_budget=3000)
    result = await sel.select("auditor", "current executor full output", "", "round_002")
    assert "E001" in result and "A001" not in result
    with pytest.raises(ValueError, match="outside permitted"):
        sel.resolve(selected("A001"), "auditor", "", store.snapshot(), {"E001"}, 1000)


@pytest.mark.asyncio
async def test_detail_upgrade_empty_missing_and_dedup(tmp_path):
    store = FileStore(tmp_path)
    await ingest(store, "Computed SHA256 bytes.\n", "executor", "round_001")
    selection = selected("E001")
    selection["raw_requests"] = [{"node_id": "E001", "read_level": "raw", "reason": "Need original evidence"}]
    sel = selector(store, [])
    entries, tokens = sel.resolve(selection, "auditor", "", store.snapshot(), {"E001"}, 500)
    assert entries[0][2] == "raw" and tokens > 0
    assert not sel.resolve(selection, "auditor", "Computed SHA256 bytes.", store.snapshot(), {"E001"}, 500)[0]
    empty = selector(store, [{"queries": ["unrelated-topic"]}])
    assert await empty.select("auditor", "", "", "round_002") == ""
    empty = selector(store, [{"queries": ["SHA256"]}, {"selected_nodes": [], "raw_requests": []}], auditor_budget=500)
    assert await empty.select("auditor", "", "", "round_002") == ""
    (tmp_path / "raw/round_001/executor_output.md").unlink()
    with pytest.raises(FileNotFoundError):
        sel.resolve(selected("E001"), "auditor", "", store.snapshot(), {"E001"}, 500)


def test_bounded_both_direction_and_permissions():
    state = {"nodes": {key: {"metadata": {"validity": "active"}, "node_type": kind} for key, kind in [("A001", "audit_context"), ("E001", "execution_context"), ("E002", "execution_context"), ("E003", "execution_context")]},
        "edges": [{"source": s, "target": t, "relation": r} for s, t, r in [("A001", "E001", "verifies"), ("E001", "E002", "depends_on"), ("E002", "E003", "related_to")]]}
    expand = RoleAwareContextSelector.expand
    assert set(expand(state, ["E001"])) == {"E001", "A001", "E002"}
    assert "E003" in expand(state, ["E001"], depth=2)
    assert set(expand(state, ["E001"], direction="incoming")) == {"E001", "A001"}
    assert set(expand(state, ["E001"], relations={"depends_on"})) == {"E001", "E002"}
    assert "A001" not in expand(state, ["E001"], allowed_types={"execution_context"})
    with pytest.raises(ValueError):
        expand(state, ["E001"], depth=3)


@pytest.mark.asyncio
async def test_budget_compaction_and_obsolete_nodes(tmp_path):
    store = FileStore(tmp_path)
    await ingest(store, "Computed SHA256 bytes.\nWrote result.\n", "executor", "round_001")
    sel = selector(store, [{"queries": ["SHA256"]}, selected("E001", "full_raw"), {"selected_nodes": [], "raw_requests": []}], auditor_budget=10)
    assert await sel.select("auditor", "mandatory stays untouched", "", "round_002") == ""
    assert sel.llm.calls[-1][0] == "compact_selection"
    old = deepcopy(store.snapshot()["nodes"]["E001"])
    old["version"] = 2
    old["metadata"]["validity"] = "superseded"
    store.commit([old], [])
    sel = selector(store, [{"queries": ["SHA256"]}, selected("E002")], auditor_budget=1000)
    assert "E001" not in await sel.select("auditor", "", "", "round_002")


@pytest.mark.asyncio
async def test_untrusted_audit_cannot_verify_execution(tmp_path):
    store = FileStore(tmp_path)
    await ingest(store, "Ran SHA256.\n", "executor", "round_001")
    text = "Independent hashlib check matches.\n"
    ops = fragments(text, "auditor")
    ops["relations"] = [{"source": "part1", "target": "E001", "relation": "verifies", "reason": "matching", "evidence_quote": text.strip()}]
    raw = store.archive.save("round_002", "auditor_output.md", text)
    llm = MockLLM([ops])
    with pytest.raises(ValueError, match="independent"):
        await GraphMaintainer(store, llm).ingest("auditor", "round_002", raw, trusted_audit=False)
    assert store.snapshot()["nodes"]["E001"]["metadata"]["reliability"] == "claimed"


def test_dynamic_budget_never_consumes_mandatory_context():
    from lh_harness.historical_context.assembly import history_budget
    config = HistoricalContextConfig(context_window=100, output_reserve=10)
    assert history_budget(config, "manager", "x" * 300, "history" * 100, 300) == 0
    assert history_budget(HistoricalContextConfig(), "manager", "mandatory", "abc" * 20, 1000) == 20


@pytest.mark.asyncio
async def test_anchor_aliases_and_bounded_incremental_payload(tmp_path):
    store = FileStore(tmp_path)
    text = "Computed digest bytes.\nWrote digest output.\n"
    operations = fragments(text)
    for f in operations["fragments"]:
        f["anchors"] = [{"title": "Digest semantics", "aliases": ["SHA256", "哈希拼接"]}]
    await ingest(store, text, "executor", "round_001", operations)
    llm = MockLLM([fragments("Recomputed digest bytes.\n")])
    raw = store.archive.save("round_002", "executor_output.md", "Recomputed digest bytes.\n")
    await GraphMaintainer(store, llm, max_candidates=1, max_anchors=1).ingest("executor", "round_002", raw)
    payload = llm.calls[0][1]
    assert len(payload["related_nodes"]) <= 1 and len(payload["existing_anchors"]) <= 1
    anchor = store.snapshot()["nodes"]["T001"]
    assert "哈希拼接" in anchor["content"]["aliases"]
    sel = selector(store, [{"queries": ["哈希拼接"]}, selected("E001")], auditor_budget=1000)
    assert "E001" in await sel.select("auditor", "", "", "round_003")
