from copy import deepcopy
import json

import pytest

from lh_harness.historical_context.schema import ContextEdge, ContextNode
from lh_harness.historical_context.storage import FileStore


def node(store, key="E001", text="Ran hashlib independently.\nWrote hash.txt.\n", role="executor"):
    raw = store.archive.save("round_001", f"{role}_output.md", text)
    ref = store.archive.reference(raw, key, 1, 1)
    return ContextNode(key, "execution_context" if role == "executor" else "audit_context",
        {"role": role, "round_id": "round_001", "report_id": role + "_1"},
        {"title": "hash", "summary": text.splitlines()[0], "search_description": "hash evidence", "details": {}},
        {"applicable_roles": ["auditor" if role == "executor" else "manager"], "reliability": "claimed", "validity": "active"}, raw_refs=[ref]).to_dict()


def test_archive_hash_levels_and_immutable(tmp_path):
    store = FileStore(tmp_path)
    n = node(store)
    ref = n["raw_refs"][0]
    assert store.archive.resolve(ref) == "Ran hashlib independently.\n"
    assert store.archive.resolve(ref, "details") == store.archive.resolve(ref)
    assert "Wrote hash.txt." in store.archive.resolve(ref, "full_raw")
    with pytest.raises(ValueError, match="immutable"):
        store.archive.save("round_001", "executor_output.md", "different")
    (tmp_path / ref["raw_file"]).write_text("corrupted")
    with pytest.raises(ValueError, match="hash"):
        store.archive.resolve(ref)


def test_storage_edges_indexes_versions_and_recovery(tmp_path, monkeypatch):
    store = FileStore(tmp_path)
    e = node(store)
    a = node(store, "A001", role="auditor")
    edge = ContextEdge("A001", "E001", "verifies", "matching independently checked hash", a["raw_refs"]).to_dict()
    store.commit([e, a], [edge, edge])
    assert len(store.snapshot()["edges"]) == 1
    assert store.neighbors("E001", direction="incoming")[0][0] == "A001"
    assert store.neighbors("A001", direction="outgoing", relations={"about"}) == []
    new = deepcopy(e)
    new["version"] = 2
    new["metadata"]["validity"] = "superseded"
    store.commit([new], [])
    assert json.loads((tmp_path / "graph/versions/E001.v1.json").read_text()) == e
    (tmp_path / "graph/incoming_index.json").write_text("broken")
    reopened = FileStore(tmp_path)
    assert json.loads((tmp_path / "graph/incoming_index.json").read_text())["E001"] == [0]
    original = reopened._materialize
    monkeypatch.setattr(reopened, "_materialize", lambda _: (_ for _ in ()).throw(OSError("disk failure")))
    with pytest.raises(OSError):
        reopened.commit([], [], processed="round_002")
    monkeypatch.setattr(reopened, "_materialize", original)
    assert "round_002" in FileStore(tmp_path).snapshot()["processed"]
    before = store.snapshot()
    with pytest.raises(ValueError):
        store.commit([], [dict(edge, target="E999")])
    assert store.snapshot() == before
    with pytest.raises(ValueError):
        store.commit([e, e], [])


def test_rejects_unbacked_verification_and_unsafe_refs(tmp_path):
    store = FileStore(tmp_path)
    e = node(store)
    e["metadata"]["reliability"] = "verified"
    with pytest.raises(ValueError, match="independent"):
        store.commit([e], [])
    with pytest.raises(ValueError, match="unsafe"):
        store.archive.reference("../secret", "E001", 1, 1)
    n = node(store)
    n["content"]["summary"] = "Invented fact"
    with pytest.raises(ValueError, match="extractive"):
        store.commit([n], [])


def test_concurrent_revision_and_multiple_relation_types(tmp_path):
    store = FileStore(tmp_path)
    e, a = node(store), node(store, "A001", role="auditor")
    revision = store.snapshot()["revision"]
    edges = [ContextEdge("A001", "E001", r, "independently associated", a["raw_refs"]).to_dict() for r in ("related_to", "supports")]
    store.commit([e, a], edges, expected_revision=revision)
    with pytest.raises(ValueError, match="concurrent"):
        store.commit([], [], expected_revision=revision)
    assert len(store.neighbors("E001")) == 2


def test_snapshot_commit_failure_leaves_prior_state(tmp_path, monkeypatch):
    import lh_harness.historical_context.storage as storage
    store = FileStore(tmp_path)
    before = store.snapshot()
    original = storage.atomic_json
    def fail(path, value):
        if path.name == "snapshot.json":
            raise OSError("injected commit failure")
        return original(path, value)
    monkeypatch.setattr(storage, "atomic_json", fail)
    with pytest.raises(OSError):
        store.commit([node(store)], [])
    assert store.snapshot() == before
    # Rejected operations may leave immutable fragments, which cannot block a
    # later valid operation reusing the same node ID with different evidence.
    monkeypatch.setattr(storage, "atomic_json", original)
    n = node(store)
    raw = store.archive.save("round_002", "executor_output.md", "Changed hash command.\n")
    n["source"]["round_id"] = "round_002"
    n["content"]["summary"] = "Changed hash command."
    n["raw_refs"] = [store.archive.reference(raw, "E001", 1, 1)]
    store.commit([n], [])
    assert "E001" in FileStore(tmp_path).snapshot()["nodes"]


def test_single_writer_serializes_concurrent_commits(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    store = FileStore(tmp_path)
    records = [node(store, f"E{i:03d}") for i in range(1, 7)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda n: store.commit([n], []), records))
    assert len(FileStore(tmp_path).snapshot()["nodes"]) == 6
    lines = (tmp_path / "graph/graph_history.jsonl").read_text().splitlines()
    assert [json.loads(line)["revision"] for line in lines] == list(range(1, 7))


def test_recover_missing_snapshot_from_nodes_edges_and_versions(tmp_path):
    store = FileStore(tmp_path)
    e, a = node(store), node(store, "A001", role="auditor")
    edge = ContextEdge("A001", "E001", "related_to", "matching hash topic", a["raw_refs"]).to_dict()
    store.commit([e, a], [edge], processed=["executor:round_001", "auditor:round_001"])
    updated = deepcopy(e)
    updated["version"] = 2
    updated["metadata"]["validity"] = "superseded"
    store.commit([updated], [])
    before = store.snapshot()
    (tmp_path / "graph/snapshot.json").unlink()
    (tmp_path / "graph/incoming_index.json").write_text("corrupted index")
    recovered = FileStore(tmp_path)
    assert recovered.snapshot() == before
    assert recovered.neighbors("E001", direction="incoming")[0][0] == "A001"
