"""Filesystem archive and single-writer graph with atomic snapshot recovery.

snapshot.json is the commit point. All requested human-readable node/edge/index
files are materialized views; reopening repairs them after an interrupted write.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import Any, Iterator

from ..supervisor.control_bus import _atomic_bytes_write, _ensure_dir_nofollow, _open_nofollow
from .schema import ContextEdge, ContextNode, RawReference, identifier


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def estimate_tokens(text: str) -> int:
    # Conservative UTF-8 estimate; real backend usage is recorded separately.
    return (len(text.encode("utf-8")) + 2) // 3


def atomic_json(path: Path, value: Any) -> None:
    _atomic_bytes_write(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def read_text(path: Path) -> str:
    fd = _open_nofollow(path)
    with os.fdopen(fd, "r", encoding="utf-8",newline="") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("archive must be a private regular file")
        return stream.read()


def scoped_path(root: Path, relative: str) -> Path:
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError("unsafe archive reference")
    path = root / rel
    for parent in [path, *path.parents]:
        if parent == root.parent:
            break
        if parent.is_symlink():
            raise ValueError("symlink in archive")
    return path


class RawArchive:
    def __init__(self, root: Path):
        self.root = root
        _ensure_dir_nofollow(root)

    def save(self, round_id: str, name: str, text: str) -> str:
        if not re.fullmatch(r"round_\d{3,}", round_id) or not re.fullmatch(r"[a-z_]+\.(md|jsonl)", name):
            raise ValueError("invalid raw archive name")
        rel = f"raw/{round_id}/{name}"
        path = scoped_path(self.root, rel)
        _ensure_dir_nofollow(path.parent)
        # O_EXCL prevents a resumed/concurrent writer from replacing a report.
        parent_fd = _open_nofollow(path.parent, directory=True)
        try:
            try:
                fd = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
            except FileExistsError:
                if read_text(path) != text:
                    raise ValueError("raw reports are immutable")
            else:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    stream.write(text)
                    stream.flush()
                    os.fsync(stream.fileno())
        finally:
            os.close(parent_fd)
        return rel

    def reference(self, raw_file: str, node_id: str, start: int, end: int) -> dict:
        identifier(node_id)
        if not re.fullmatch(r"raw/round_\d{3,}/[a-z_]+\.(md|jsonl)", raw_file):
            raise ValueError("unsafe raw reference")
        raw = read_text(scoped_path(self.root, raw_file))
        lines = raw.splitlines(keepends=True)
        if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
            raise ValueError("invalid raw line range")
        fragment = "".join(lines[start - 1:end])
        fragment_file = f"fragments/{node_id}.{digest(fragment)[:16]}.md"
        _ensure_dir_nofollow(self.root / "fragments")
        path = scoped_path(self.root, fragment_file)
        if path.exists():
            if read_text(path) != fragment:
                raise ValueError("fragment is immutable")
        else:
            _atomic_bytes_write(path, fragment.encode())
        return asdict(RawReference(raw_file, fragment_file, f"{node_id}_source", start, end, digest(fragment), digest(raw)))

    def resolve(self, ref: dict, level: str = "raw") -> str:
        if not re.fullmatch(r"raw/round_\d{3,}/[a-z_]+\.(md|jsonl)", ref["raw_file"]) or not re.fullmatch(r"fragments/[AETPRVC]\d{3,}\.[0-9a-f]{16}\.md", ref["fragment_file"]):
            raise ValueError("unsafe archive reference")
        raw = read_text(scoped_path(self.root, ref["raw_file"]))
        if digest(raw) != ref["raw_hash"]:
            raise ValueError("raw content hash mismatch")
        lines = raw.splitlines(keepends=True)
        if not 1 <= ref["start_line"] <= ref["end_line"] <= len(lines):
            raise ValueError("invalid raw line range")
        fragment = "".join(lines[ref["start_line"] - 1:ref["end_line"]])
        if digest(fragment) != ref["content_hash"]:
            raise ValueError("fragment hash mismatch")
        if level == "details":
            details = read_text(scoped_path(self.root, ref["fragment_file"]))
            if digest(details) != ref["content_hash"]:
                raise ValueError("details hash mismatch")
            return details
        if level == "full_raw":
            return raw
        if level != "raw":
            raise ValueError("unknown read level")
        return fragment


class FileStore:
    def __init__(self, root: str | Path):
        self.root = Path(root).absolute()
        self.graph = self.root / "graph"
        for path in (self.root, self.graph, self.graph / "nodes", self.graph / "anchors", self.graph / "versions"):
            _ensure_dir_nofollow(path)
        self.archive = RawArchive(self.root)
        with self.lock():
            self._materialize(self._load())

    @contextmanager
    def lock(self) -> Iterator[None]:
        path = self.graph / ".lock"
        parent_fd = _open_nofollow(self.graph, directory=True)
        try:
            fd = os.open(path.name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)
        with os.fdopen(fd, "a") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("graph lock must be a private regular file")
            fcntl.flock(stream, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)

    def _load(self) -> dict:
        path = self.graph / "snapshot.json"
        if path.exists():
            try:
                state = json.loads(read_text(path))
                state.setdefault("sources", {})
                return state
            except json.JSONDecodeError:
                pass
        # Recover from the requested node/edge files if the extra atomic
        # snapshot is lost. Never turn an existing graph into an empty graph.
        state = {"revision": 0, "nodes": {}, "edges": [], "versions": {}, "history": [], "processed": [], "sources": {}}
        for directory in ("nodes", "anchors"):
            for node_path in sorted((self.graph / directory).glob("*.json")):
                node = ContextNode(**json.loads(read_text(node_path)))
                node.validate()
                if node_path.stem != node.node_id or node.node_id in state["nodes"]:
                    raise ValueError("invalid recovered node identity")
                for ref in node.raw_refs:
                    self.archive.resolve(ref)
                if node.metadata.get('schema_version')==2 and node.node_type!='semantic_anchor':
                    from .evidence_validator import validate_node_evidence
                    validate_node_evidence(self.archive,node)
                state["nodes"][node.node_id] = node.to_dict()
        for version_path in sorted((self.graph / "versions").glob("*.json")):
            node = ContextNode(**json.loads(read_text(version_path)))
            node.validate()
            if version_path.stem != f"{node.node_id}.v{node.version}":
                raise ValueError("invalid recovered version identity")
            state["versions"][version_path.stem] = node.to_dict()
        for name, field in (("edges", "edges"), ("graph_history", "history")):
            records_path = self.graph / f"{name}.jsonl"
            if records_path.exists():
                state[field] = [json.loads(line) for line in read_text(records_path).splitlines() if line.strip()]
        for edge in state["edges"]:
            ContextEdge(**edge).validate(state["nodes"])
        for entry in state["history"]:
            state["sources"].update(entry.get("source_updates", {}))
            state["revision"] = max(state["revision"], entry["revision"])
            processed = entry.get("processed", "")
            for key in ([processed] if isinstance(processed, str) else processed):
                if key and key not in state["processed"]:
                    state["processed"].append(key)
        if state["nodes"] or state["history"]:
            atomic_json(path, state)
        return state

    def snapshot(self) -> dict:
        with self.lock():
            return self._load()

    def commit(self, nodes: list[dict], edges: list[dict], *, processed: str | list[str] = "", expected_revision: int | None = None, source_updates: dict | None = None,strict_edges:bool=False) -> None:
        with self.lock():
            state = self._load()
            if expected_revision is not None and expected_revision != state["revision"]:
                raise ValueError("concurrent graph update; retry incremental extraction")
            state = deepcopy(state)
            seen = set()
            for record in nodes:
                node = ContextNode(**record)
                node.validate()
                if node.node_id in seen:
                    raise ValueError("duplicate operation id")
                seen.add(node.node_id)
                old = state["nodes"].get(node.node_id)
                if old:
                    if node.version != old["version"] + 1 or node.source != old["source"] or node.raw_refs != old["raw_refs"] or node.content != old["content"]:
                        raise ValueError("version update must preserve historical evidence")
                    if old["node_type"] != node.node_type:
                        raise ValueError("cannot change node type")
                    state["versions"][f'{node.node_id}.v{old["version"]}'] = old
                elif node.version != 1:
                    raise ValueError("new nodes start at version 1")
                if node.metadata.get("schema_version") == 2 and node.node_type != "semantic_anchor":
                    from .evidence_validator import validate_node_evidence
                    validate_node_evidence(self.archive, node)
                for ref in node.raw_refs:
                    fragment = self.archive.resolve(ref)
                    if node.metadata.get("schema_version") != 2 and node.content["summary"] not in fragment:
                        raise ValueError("summary must be an extractive source span")
                    proof = node.content.get("details", {}).get("independent_evidence")
                    if proof and node.metadata.get("schema_version") != 2 and (node.node_type != "audit_context" or proof not in fragment):
                        raise ValueError("independent evidence must be an audit source span")
                state["nodes"][node.node_id] = node.to_dict()
            all_nodes = state["nodes"]
            for node in all_nodes.values():
                for anchor in node["anchors"]:
                    if anchor not in all_nodes or all_nodes[anchor]["node_type"] != "semantic_anchor":
                        raise ValueError("missing anchor")
            existing = {(e["source"], e["target"], e["relation"]) for e in state["edges"]}
            for record in edges:
                edge = ContextEdge(**record)
                edge.validate(all_nodes)
                for ref in edge.evidence_refs:
                    self.archive.resolve(ref)
                key = edge.source, edge.target, edge.relation
                if strict_edges and key in existing:
                    previous=next(e for e in state['edges'] if (e['source'],e['target'],e['relation'])==key)
                    if ContextEdge(**previous).to_dict()!=edge.to_dict():
                        raise ValueError('conflicting existing relation; preserve it and use a new evidenced audit node with revalidates/supersedes/contradicts')
                if key not in existing:
                    state["edges"].append(edge.to_dict())
                    existing.add(key)
            # Verification requires a directed auditor edge and explicit independent evidence.
            for node in nodes:
                if (node["node_type"] == "execution_context" or node["source"]["role"] == "executor") and node["metadata"]["reliability"] == "verified":
                    proofs = [e for e in state["edges"] if e["target"] == node["node_id"] and e["relation"] in {"verifies", "revalidates"}]
                    validations = [e for e in state['edges'] if e['source'] == node['node_id'] and e['relation'] == 'validated_by' and e.get('validity', 'active') == 'active']
                    independent = any(all_nodes[e['target']]['source']['role'] == 'auditor' and all_nodes[e['target']]['metadata']['reliability'] == 'verified' and all_nodes[e['target']]['content'].get('details', {}).get('independent_evidence') for e in validations)
                    if not independent and not any(e.get('validity', 'active') == 'active' and all_nodes[e["source"]]["node_type"] == "audit_context" and all_nodes[e["source"]]["metadata"]["reliability"] == "verified" and all_nodes[e["source"]]["content"].get("details", {}).get("independent_evidence") for e in proofs):
                        raise ValueError("executor claim has no independent audit evidence")
            state["revision"] += 1
            state["sources"].update(source_updates or {})
            for report_key in ([processed] if isinstance(processed, str) else processed):
                if report_key and report_key not in state["processed"]:
                    state["processed"].append(report_key)
            state["history"].append({"revision": state["revision"], "nodes": [n["node_id"] for n in nodes], "edges": edges, "processed": processed, "source_updates": source_updates or {}})
            # No writes to canonical state occur until every operation validates.
            atomic_json(self.graph / "snapshot.json", state)
            self._materialize(state)

    def _materialize(self, state: dict) -> None:
        incoming: dict[str, list[int]] = {key: [] for key in state["nodes"]}
        outgoing: dict[str, list[int]] = {key: [] for key in state["nodes"]}
        semantic = {}
        for key, node in state["nodes"].items():
            directory = "anchors" if node["node_type"] == "semantic_anchor" else "nodes"
            atomic_json(self.graph / directory / f"{key}.json", node)
            if directory == "anchors":
                semantic[key] = {"title": node["content"]["title"], "search_description": node["content"]["search_description"], "aliases": node["content"].get("aliases", []), "task_tags": node["metadata"].get("task_tags", []), 'associated_node_ids':[n['node_id'] for n in state['nodes'].values() if key in n['anchors']]}
        for key, node in state["versions"].items():
            atomic_json(self.graph / "versions" / f"{key}.json", node)
        for index, edge in enumerate(state["edges"]):
            outgoing[edge["source"]].append(index)
            incoming[edge["target"]].append(index)
        for name, value in (("incoming_index", incoming), ("outgoing_index", outgoing), ("semantic_index", semantic)):
            atomic_json(self.graph / f"{name}.json", value)
        for name, records in (("edges", state["edges"]), ("graph_history", state["history"])):
            _atomic_bytes_write(self.graph / f"{name}.jsonl", "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in records).encode())
        atomic_json(self.graph / "manifest.json", {"schema_version": 2 if any(n['metadata'].get('schema_version') == 2 for n in state['nodes'].values()) else 1, "revision": state["revision"], "nodes": len(state["nodes"]), "edges": len(state["edges"])})

    def rebuild_indexes(self) -> None:
        with self.lock():
            self._materialize(self._load())

    def neighbors(self, node_id: str, *, direction: str = "both", relations: set[str] | None = None) -> list[tuple[str, dict]]:
        if direction not in {"incoming", "outgoing", "both"}:
            raise ValueError("invalid direction")
        state = self.snapshot()
        found = []
        for edge in state["edges"]:
            if relations is not None and edge["relation"] not in relations:
                continue
            if direction in {"outgoing", "both"} and edge["source"] == node_id:
                found.append((edge["target"], edge))
            if direction in {"incoming", "both"} and edge["target"] == node_id:
                found.append((edge["source"], edge))
        return found
