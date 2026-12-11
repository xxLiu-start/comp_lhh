import json
import sqlite3

import pytest

from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.metrics import Metrics
from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.types import EpisodeResult
from lh_harness.historical_context.context_graph_v3 import (
    ContextGraphV3Maintainer,
    ContextGraphV3Retriever,
    ContextGraphV3Store,
)


class MockContextLLM:
    def __init__(self, action="EXPAND"):
        self.action = action
        self.calls = []

    async def __call__(self, purpose, payload):
        self.calls.append((purpose, payload))
        if purpose == "summarize_context_batch":
            return {
                "nodes": [
                    {
                        "chunk_index": chunk["chunk_index"],
                        "skip": False,
                        "title": "Docker startup failure",
                        "summary": "Docker Compose failed because APP_ENV was missing.",
                        "node_type": "observation",
                        "keywords": ["Docker", "Compose", "APP_ENV", "environment"],
                        "search_description": "Docker Compose startup failure missing APP_ENV environment variable",
                        "relations": [],
                    }
                    for chunk in payload["chunks"]
                ]
            }
        if purpose == "select_context_nodes":
            return {
                "choices": [
                    {
                        "node_id": payload["candidate_nodes"][0]["node_id"],
                        "action": self.action,
                        "reason": "The current task concerns the same Docker environment variable.",
                    }
                ]
            }
        if purpose == "select_context_expansion":
            return {"choices": []}
        raise AssertionError(f"unexpected graph LLM operation: {purpose}")


def make_config(tmp_path):
    return HistoricalContextConfig(
        enabled=True,
        version="v3",
        root=str(tmp_path),
        manager_budget=20_000,
        auditor_budget=20_000,
        require_exact_tokens=False,
        context_chunk_lines=20,
        context_chunk_chars=4000,
        context_chunk_batch_size=4,
        context_candidate_limit=10,
        context_neighbor_limit=8,
    )


@pytest.mark.asyncio
async def test_v3_single_round_build_then_select_and_expand_raw_context(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="EXPAND")
    metrics = Metrics(tmp_path / "metrics.json")
    raw_text = (
        "Task: configure the Docker environment.\n"
        "Command: docker compose up -d\n"
        "Error: APP_ENV is missing from the environment.\n"
        "Next: inspect the environment file.\n"
    )
    raw_file = store.archive.save("round_001", "executor_output.md", raw_text)

    await ContextGraphV3Maintainer(store, llm, config, metrics).ingest(
        "executor", "round_001", [raw_file]
    )

    stats = store.stats()
    assert stats["nodes"] == 1
    assert stats["sources"]["processed"] == 1
    node = store.search("Docker APP_ENV environment missing", before_round=2, limit=10)[0]
    assert node["summary"] in raw_text or node["summary"] == "Docker Compose failed because APP_ENV was missing."
    assert node["raw_refs"][0]["raw_file"] == raw_file

    # The SQLite graph stores summaries and references, not the full source.
    with sqlite3.connect(store.db_path) as conn:
        stored = conn.execute(
            "SELECT summary,raw_refs FROM nodes WHERE node_id=?", (node["node_id"],)
        ).fetchone()
    assert raw_text not in stored[0]
    assert raw_text not in stored[1]

    selected = await ContextGraphV3Retriever(store, llm, config, metrics).select(
        "manager",
        mandatory="Current task: fix Docker APP_ENV environment configuration.",
        original="",
        round_id="round_002",
        query_context="Docker APP_ENV environment configuration missing",
    )
    assert "APP_ENV is missing" in selected
    assert "docker compose up -d" in selected
    assert llm.calls[-1][0] == "select_context_nodes"


@pytest.mark.asyncio
async def test_v3_summary_choice_does_not_read_raw_source(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="SUMMARY")
    metrics = Metrics(tmp_path / "metrics.json")
    raw_file = store.archive.save(
        "round_001", "auditor_report.md",
        "Audit: the Docker environment variable is missing.\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, metrics).ingest(
        "auditor", "round_001", [raw_file]
    )

    retriever = ContextGraphV3Retriever(store, llm, config, metrics)
    selected = await retriever.select(
        "manager",
        mandatory="Current task: Docker environment.",
        original="",
        round_id="round_002",
        query_context="Docker environment variable",
    )
    assert "Docker Compose failed because APP_ENV was missing." in selected
    assert retriever.last_session["expanded_node_ids"] == []
    assert retriever.last_session["injected_node_ids"]


@pytest.mark.asyncio
async def test_v3_no_candidates_returns_empty_context_not_original_history(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM()
    metrics = Metrics(tmp_path / "metrics.json")
    retriever = ContextGraphV3Retriever(store, llm, config, metrics)
    original_history = "DO_NOT_INJECT_THIS_ORIGINAL_HISTORY"
    selected = await retriever.select(
        "manager",
        mandatory="Current task: configure an unrelated database.",
        original=original_history,
        round_id="round_002",
        query_context="unrelated database migration",
    )
    assert selected == ""
    assert original_history not in selected
    assert retriever.last_session["stop_reason"] == "no_graph_candidates"
    assert retriever.last_session["injected_node_ids"] == []


@pytest.mark.asyncio
async def test_v3_corrupt_raw_reference_fails_closed(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="EXPAND")
    metrics = Metrics(tmp_path / "metrics.json")
    raw_file = store.archive.save(
        "round_001", "executor_output.md",
        "Docker startup failed because APP_ENV was missing.\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "executor", "round_001", [raw_file]
    )
    node = store.search("Docker APP_ENV missing", before_round=2, limit=1)[0]
    (store.root / raw_file).write_text("tampered content\n", encoding="utf-8")

    with pytest.raises(ValueError, match="raw content hash mismatch"):
        store.read_full(node)


@pytest.mark.asyncio
async def test_v3_incremental_ingest_does_not_duplicate_processed_source(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM()
    metrics = Metrics(tmp_path / "metrics.json")
    raw_file = store.archive.save(
        "round_001", "executor_output.md",
        "Docker startup failed because APP_ENV was missing.\n",
    )
    maintainer = ContextGraphV3Maintainer(store, llm, config, None)
    await maintainer.ingest("executor", "round_001", [raw_file])
    first_calls = len(llm.calls)
    first_stats = store.stats()
    await maintainer.ingest("executor", "round_001", [raw_file])
    assert len(llm.calls) == first_calls
    assert store.stats()["nodes"] == first_stats["nodes"] == 1


@pytest.mark.asyncio
async def test_v3_harness_archive_and_role_selection_uses_only_graph_context(tmp_path):
    config = make_config(tmp_path)
    llm = MockContextLLM(action="EXPAND")
    graph = HistoricalContextGraph(
        config=config, benchmark="fixture", task_id="task", run_id="trial", llm=llm
    )
    prompt = "Current task: configure Docker APP_ENV in the deployment environment.\\n"
    output = "Docker startup failed because APP_ENV was missing.\\n"
    result = EpisodeResult(status="done", actions_log='{"tool":"docker compose up"}\\n')

    await graph.archive(
        "executor", "round_001", output, result, None, None, None,
        prompt_text=prompt,
    )

    root = graph.store.root
    assert (root / "raw/round_001/executor_input_prompt.md").read_text() == prompt
    assert (root / "raw/round_001/executor_output.md").read_text() == output
    assert (root / "raw/round_001/executor_tool_trace.jsonl").is_file()
    assert graph.v3_store.stats()["nodes"] >= 2

    selected = await graph.choose(
        "manager",
        mandatory="Current task: configure Docker APP_ENV.",
        original="DO_NOT_USE_RAW_ROUND_HISTORY",
        round_id="round_002",
        rounds=[],
        agent=None,
        env=None,
        budget=None,
        query_context="Docker APP_ENV deployment environment missing",
    )
    assert selected
    assert "DO_NOT_USE_RAW_ROUND_HISTORY" not in selected
    assert graph.last_selections["manager"]["injected_node_ids"]


@pytest.mark.asyncio
async def test_v3_context_manager_returns_empty_history_when_graph_has_no_nodes(tmp_path):
    config = make_config(tmp_path)
    graph = HistoricalContextGraph(
        config=config, benchmark="fixture", task_id="empty", run_id="trial",
        llm=MockContextLLM(),
    )
    selected = await graph.choose(
        "manager",
        mandatory="Current task: unrelated database migration.",
        original="DO_NOT_INJECT_ORIGINAL_HISTORY",
        round_id="round_002",
        rounds=[],
        agent=None,
        env=None,
        budget=None,
        query_context="unrelated database migration",
    )
    assert selected == ""
    assert graph.last_selections["manager"]["injected_node_ids"] == []


