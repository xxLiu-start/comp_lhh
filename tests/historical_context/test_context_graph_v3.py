import json
import sqlite3
from pathlib import Path

import pytest

from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.metrics import Metrics
from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.types import EpisodeResult
from lh_harness.historical_context.context_graph_v3 import (
    ContextGraphV3Maintainer,
    ContextGraphV3Retriever,
    ContextGraphV3Store,
    GraphConstructionError,
    GraphRetrievalError,
)


class MockContextLLM:
    def __init__(self, action="EXPAND", skip_chunks=False):
        self.action = action
        self.skip_chunks = skip_chunks
        self.calls = []

    async def __call__(self, purpose, payload):
        self.calls.append((purpose, payload))
        if purpose == "summarize_episode_root":
            return {
                "title": "Docker deployment history",
                "summary": "Historical Docker environment configuration and validation experience.",
                "search_description": "Docker Compose APP_ENV deployment environment failure and repair",
                "keywords": ["Docker", "Compose", "APP_ENV", "deployment"],
            }
        if purpose == "summarize_context_batch":
            return {
                "nodes": [
                    {
                        "chunk_index": chunk["chunk_index"],
                        "skip": self.skip_chunks,
                        "skip_reason": "Pure repeated diagnostic noise." if self.skip_chunks else "",
                        "evidence_quote": chunk["text"].strip(),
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
        if purpose == "plan_context_graph_search":
            return {"queries": [payload["current_task_context"][:240]]}
        if purpose == "select_context_nodes":
            candidate = next(
                (node for node in payload["candidate_nodes"] if node["node_type"] != "episode_root"),
                payload["candidate_nodes"][0],
            )
            return {
                "choices": [
                    {
                        "node_id": candidate["node_id"],
                        "action": self.action,
                        "reason": "The current task concerns the same Docker environment variable.",
                    }
                ]
            }
        if purpose == "select_context_expansion":
            return {"choices": []}
        raise AssertionError(f"unexpected graph LLM operation: {purpose}")


def make_config(tmp_path, **overrides):
    values = dict(
        enabled=True,
        version="v4",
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
    values.update(overrides)
    return HistoricalContextConfig(**values)


def test_v4_config_file_loads_explicit_v4_mode():
    config_path = Path(__file__).resolve().parents[2] / "configs" / "historical_context.toml"
    config = HistoricalContextConfig.load(config_path)
    assert config.version == "v4"
    assert config.context_semantic_search is False
    assert config.context_max_navigation_hops == 2
    assert config.context_max_navigation_nodes == 32


class FakeEmbeddingClient:
    async def embed(self, texts):
        return [[1.0, 0.0, 0.0] for _ in texts]


@pytest.mark.asyncio
async def test_v4_source_manifest_builds_episode_root_and_selects_raw_context(tmp_path):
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
    raw_file = store.archive.save("round_001", "auditor_report.md", raw_text)

    await ContextGraphV3Maintainer(store, llm, config, metrics).ingest(
        "auditor", "round_001", [raw_file]
    )

    stats = store.stats()
    assert stats["nodes"] == 2
    assert stats["sources"]["ready"] == 1
    manifest = store.source_manifests(before_round=2, roles=("auditor",))[0]
    assert manifest["status"] == "ready"
    assert manifest["root_node_id"]
    root = store.get_node(manifest["root_node_id"])
    assert root["node_type"] == "episode_root"
    node = next(
        node for node in store.search("Docker APP_ENV environment missing", before_round=2, limit=10)
        if node["node_type"] != "episode_root"
    )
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
    assert any(purpose == "plan_context_graph_search" for purpose, _ in llm.calls)
    assert any(purpose == "select_context_nodes" for purpose, _ in llm.calls)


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
async def test_v3_missing_graph_nodes_with_prior_history_raises(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM()
    metrics = Metrics(tmp_path / "metrics.json")
    retriever = ContextGraphV3Retriever(store, llm, config, metrics)
    original_history = "A prior execution trajectory should have graph nodes."
    with pytest.raises(GraphRetrievalError, match="no role-authorized nodes"):
        await retriever.select(
            "manager",
            mandatory="Current task: configure an unrelated database.",
            original=original_history,
            round_id="round_002",
            query_context="unrelated database migration",
        )
    assert retriever.last_session["stop_reason"] == "no_graph_candidates"
    assert retriever.last_session["injected_node_ids"] == []


@pytest.mark.asyncio
async def test_v3_first_round_without_history_is_not_an_error(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM()
    metrics = Metrics(tmp_path / "metrics.json")
    graph = HistoricalContextGraph(
        config=config, benchmark="fixture", task_id="first-round", run_id="trial", llm=llm
    )
    selected = await graph.choose(
        "manager", mandatory="New task", original="", round_id="round_001",
        rounds=[], agent=None, env=None, budget=None, query_context="New task",
    )
    assert selected == ""
    assert graph.last_selections["manager"]["stop_reason"] == "first_round_no_historical_experience"
    assert llm.calls == []


@pytest.mark.asyncio
async def test_v4_unreadable_prior_source_fails_graph_construction_barrier(tmp_path):
    config = make_config(tmp_path)
    graph = HistoricalContextGraph(
        config=config, benchmark="fixture", task_id="missing-nodes", run_id="trial",
        llm=MockContextLLM(),
    )
    graph.v3_store.mark_source(
        "auditor:round_001:raw/round_001/auditor_report.md:hash",
        "raw/round_001/auditor_report.md", "auditor", "round_001", "partial",
        "node extraction failed",
    )
    with pytest.raises(GraphConstructionError, match="cannot reconcile historical source"):
        await graph.choose(
            "manager", mandatory="Current task: configure database.", original="",
            round_id="round_002", rounds=[], agent=None, env=None, budget=None,
            query_context="unrelated database migration",
        )


@pytest.mark.asyncio
async def test_v3_candidates_rejected_by_selector_raise_graph_error(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="SKIP")
    raw_file = store.archive.save(
        "round_001", "auditor_report.md",
        "Docker startup failed because APP_ENV was missing.\\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "auditor", "round_001", [raw_file]
    )
    retriever = ContextGraphV3Retriever(store, llm, config, Metrics(tmp_path / "metrics.json"))
    with pytest.raises(GraphRetrievalError, match="selector returned no usable nodes"):
        await retriever.select(
            "manager", mandatory="Fix Docker APP_ENV", original="prior history exists",
            round_id="round_002", query_context="Docker APP_ENV missing",
        )


@pytest.mark.asyncio
async def test_v4_all_chunks_skipped_still_commits_episode_root(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(skip_chunks=True)
    raw_file = store.archive.save(
        "round_001", "executor_output.md",
        "Repeated diagnostic heartbeat.\\nRepeated diagnostic heartbeat.\\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "executor", "round_001", [raw_file]
    )
    manifest = store.source_manifests(before_round=2, roles=("executor",))[0]
    assert manifest["status"] == "ready"
    assert manifest["created_nodes"] == 1
    assert manifest["root_node_id"]
    root = store.get_node(manifest["root_node_id"])
    assert root["node_type"] == "episode_root"
    with store._connect() as conn:
        statuses = [row["status"] for row in conn.execute(
            "SELECT status FROM source_chunks WHERE source_key=? ORDER BY chunk_index",
            (manifest["source_key"],),
        )]
    assert statuses and set(statuses) == {"skipped"}


@pytest.mark.asyncio
async def test_v4_root_only_episode_can_expand_raw_when_llm_requests_details(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="EXPAND", skip_chunks=True)
    raw_text = "Only raw execution trace remains after boilerplate filtering.\\n"
    raw_file = store.archive.save("round_001", "auditor_report.md", raw_text)
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "auditor", "round_001", [raw_file]
    )
    selected = await ContextGraphV3Retriever(
        store, llm, config, Metrics(tmp_path / "metrics.json")
    ).select(
        "manager", mandatory="Current task: inspect the previous deployment trace.",
        original="", round_id="round_002", query_context="previous deployment trace",
    )
    assert "Only raw execution trace remains" in selected


@pytest.mark.asyncio
async def test_v4_retries_failed_chunk_extraction_before_graph_ready(tmp_path):
    config = make_config(tmp_path, context_construction_retries=1)
    store = ContextGraphV3Store(tmp_path / "run")
    class FlakyContextLLM(MockContextLLM):
        def __init__(self):
            super().__init__()
            self.failed_once = False

        async def __call__(self, purpose, payload):
            if purpose == "summarize_context_batch" and not self.failed_once:
                self.failed_once = True
                raise RuntimeError("temporary summarizer interruption")
            return await super().__call__(purpose, payload)

    llm = FlakyContextLLM()
    raw_file = store.archive.save(
        "round_001", "executor_output.md",
        "Docker startup failed because APP_ENV was missing.\\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "executor", "round_001", [raw_file]
    )
    manifest = store.source_manifests(before_round=2, roles=("executor",))[0]
    assert llm.failed_once
    assert manifest["status"] == "ready"
    assert manifest["root_node_id"]


@pytest.mark.asyncio
async def test_v4_resegments_changed_source_and_deactivates_stale_nodes(tmp_path):
    config = make_config(tmp_path, context_chunk_lines=20)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM()
    raw_file = store.archive.save(
        "round_001", "executor_output.md",
        "Inspect the environment.\nFind the missing APP_ENV value.\n"
        "Repair the configuration.\nVerify the deployment.\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "executor", "round_001", [raw_file]
    )
    first_manifest = store.source_manifests(before_round=2, roles=("executor",))[0]
    old_root_id = first_manifest["root_node_id"]
    old_nodes = store.source_nodes(first_manifest["source_key"])
    assert len(old_nodes) == 1

    resegmented_config = make_config(tmp_path, context_chunk_lines=1)
    await ContextGraphV3Maintainer(store, llm, resegmented_config, None).ingest(
        "executor", "round_001", [raw_file]
    )
    new_manifest = store.source_manifests(before_round=2, roles=("executor",))[0]
    assert new_manifest["status"] == "ready"
    assert new_manifest["expected_chunks"] == 4
    assert new_manifest["root_node_id"] != old_root_id
    assert len(store.source_nodes(new_manifest["source_key"])) == 4
    assert store.get_node(old_root_id) is None


@pytest.mark.asyncio
async def test_v4_reconciliation_repairs_missing_postings_and_root_edges(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM()
    raw_file = store.archive.save(
        "round_001", "auditor_report.md",
        "Docker deployment failure because APP_ENV was missing.\\n",
    )
    maintainer = ContextGraphV3Maintainer(store, llm, config, None)
    await maintainer.ingest("auditor", "round_001", [raw_file])
    manifest = store.source_manifests(before_round=2, roles=("auditor",))[0]
    child = store.source_nodes(manifest["source_key"])[0]
    with store._connect() as conn:
        conn.execute("DELETE FROM postings WHERE node_id=?", (child["node_id"],))
        conn.execute(
            "DELETE FROM edges WHERE source=? AND target=? AND relation='CONTAINS'",
            (manifest["root_node_id"], child["node_id"]),
        )

    await maintainer.repair_unready_sources(
        before_round=2, roles=("auditor",)
    )
    store.assert_sources_ready(before_round=2, roles=("auditor",))
    assert store.search(
        "Docker APP_ENV missing", before_round=2, limit=10, roles=("auditor",)
    )
    with store._connect() as conn:
        edge_count = conn.execute(
            "SELECT COUNT(*) AS n FROM edges WHERE source=? AND target=? AND relation='CONTAINS'",
            (manifest["root_node_id"], child["node_id"]),
        ).fetchone()["n"]
    assert edge_count == 1


@pytest.mark.asyncio
async def test_v4_auditor_can_retrieve_executor_from_same_round(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="SUMMARY")
    raw_file = store.archive.save(
        "round_001", "executor_output.md",
        "Executor completed the Docker configuration and verified APP_ENV.\\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "executor", "round_001", [raw_file]
    )

    retriever = ContextGraphV3Retriever(
        store, llm, config, Metrics(tmp_path / "metrics.json")
    )
    selected = await retriever.select(
        "auditor", mandatory="Audit the current Executor result.",
        original="", round_id="round_001",
        query_context="Docker APP_ENV configuration verification",
    )
    assert "Docker Compose failed because APP_ENV was missing." in selected
    assert retriever.last_session["injected_node_ids"]


@pytest.mark.asyncio
async def test_v4_manager_does_not_retrieve_current_round_auditor(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="SUMMARY")
    raw_file = store.archive.save(
        "round_001", "auditor_report.md",
        "Current round audit reports Docker APP_ENV verification.\\n",
    )
    await ContextGraphV3Maintainer(store, llm, config, None).ingest(
        "auditor", "round_001", [raw_file]
    )
    retriever = ContextGraphV3Retriever(
        store, llm, config, Metrics(tmp_path / "metrics.json")
    )
    with pytest.raises(GraphRetrievalError, match="no role-authorized nodes"):
        await retriever.select(
            "manager", mandatory="Manager current round prompt.",
            original="", round_id="round_001",
            query_context="Docker APP_ENV verification",
        )


@pytest.mark.asyncio
async def test_v4_manager_candidates_are_limited_to_auditor_sources(tmp_path):
    config = make_config(tmp_path)
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="SUMMARY")
    for role, filename in (
        ("executor", "executor_output.md"),
        ("auditor", "auditor_report.md"),
    ):
        raw_file = store.archive.save(
            "round_001", filename,
            "Docker deployment history contains APP_ENV verification.\\n",
        )
        await ContextGraphV3Maintainer(store, llm, config, None).ingest(
            role, "round_001", [raw_file]
        )
    retriever = ContextGraphV3Retriever(store, llm, config, Metrics(tmp_path / "metrics.json"))
    await retriever.select(
        "manager", mandatory="Current task: Docker APP_ENV deployment.",
        original="", round_id="round_002", query_context="Docker APP_ENV deployment",
    )
    selection_payload = next(payload for purpose, payload in llm.calls if purpose == "select_context_nodes")
    assert selection_payload["allowed_source_roles"] == ["auditor"]
    assert {node["role"] for node in selection_payload["candidate_nodes"]} == {"auditor"}


@pytest.mark.asyncio
async def test_v4_semantic_embeddings_recall_paraphrased_history(tmp_path):
    config = make_config(
        tmp_path, context_semantic_search=True,
        context_embedding_base_url="http://embedding.test/v1",
        context_embedding_model="fake-embed",
    )
    store = ContextGraphV3Store(tmp_path / "run")
    llm = MockContextLLM(action="SUMMARY")
    embedder = FakeEmbeddingClient()
    raw_file = store.archive.save(
        "round_001", "auditor_report.md",
        "NCCL multi-node communication timeout was resolved after a configuration repair.\\n",
    )
    await ContextGraphV3Maintainer(
        store, llm, config, None, embedding_client=embedder
    ).ingest("auditor", "round_001", [raw_file])
    store.search = lambda *args, **kwargs: []
    retriever = ContextGraphV3Retriever(
        store, llm, config, Metrics(tmp_path / "metrics.json"),
        embedding_client=embedder,
    )
    selected = await retriever.select(
        "manager", mandatory="Current task: distributed GPU hang.",
        original="", round_id="round_002",
        query_context="GPU workers are blocked on collective communication",
    )
    assert selected
    assert retriever.last_session["semantic_candidate_count"] > 0
    store.assert_sources_ready(
        before_round=2, roles=("auditor",), embedding_model="fake-embed"
    )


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
    assert store.stats()["nodes"] == first_stats["nodes"] == 2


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
        "auditor",
        mandatory="Current task: configure Docker APP_ENV.",
        original="DO_NOT_USE_RAW_ROUND_HISTORY",
        round_id="round_001",
        rounds=[],
        agent=None,
        env=None,
        budget=None,
        query_context="Docker APP_ENV deployment environment missing",
    )
    assert selected
    assert "DO_NOT_USE_RAW_ROUND_HISTORY" not in selected
    assert graph.last_selections["auditor"]["injected_node_ids"]


@pytest.mark.asyncio
async def test_v4_nonempty_original_history_without_manifest_fails_closed(tmp_path):
    config = make_config(tmp_path)
    graph = HistoricalContextGraph(
        config=config, benchmark="fixture", task_id="missing-manifest", run_id="trial",
        llm=MockContextLLM(),
    )
    with pytest.raises(GraphRetrievalError, match="no role-authorized nodes"):
        await graph.choose(
            "manager",
            mandatory="Current task: configure Docker.",
            original="Previous Auditor report: Docker deployment failed.",
            round_id="round_002",
            rounds=[], agent=None, env=None, budget=None,
            query_context="Docker deployment failure",
        )


@pytest.mark.asyncio
async def test_v4_context_manager_propagates_graph_retrieval_error(tmp_path):
    config = make_config(tmp_path)
    llm = MockContextLLM()
    graph = HistoricalContextGraph(
        config=config, benchmark="fixture", task_id="empty", run_id="trial",
        llm=llm,
    )
    raw_file = graph.store.archive.save(
        "round_001", "auditor_report.md",
        "A prior audit records a Docker deployment verification.\\n",
    )
    await ContextGraphV3Maintainer(graph.v3_store, llm, config, graph.metrics).ingest(
        "auditor", "round_001", [raw_file]
    )
    graph.v3_store.search = lambda *args, **kwargs: []
    graph.v3_store.episode_roots = lambda *args, **kwargs: []
    with pytest.raises(GraphRetrievalError, match="no role-authorized nodes"):
        await graph.choose(
            "manager",
            mandatory="Current task: unrelated database migration.",
            original="",
            round_id="round_002",
            rounds=[],
            agent=None,
            env=None,
            budget=None,
            query_context="unrelated database migration",
        )


