"""Validated, provider independent graph records. Only optional report fragments live here."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any

NODE_TYPES = {"audit_context": "A", "execution_context": "E", "semantic_anchor": "T", "problem_context": "P", "repair_context": "R", "verification_context": "V"}
RELATIONS = {"about", "verifies", "depends_on", "supports", "revalidates", "supersedes", "contradicts", "related_to", "identifies", "caused_by", "repaired_by", "validated_by", "applies_to", "diagnosed_by"}
RELIABILITY = {"claimed", "verified", "disputed", "invalid", "unknown"}
VALIDITY = {"active", "superseded", "disputed", "invalid"}
ROLE_TYPES = {"manager": "audit_context", "auditor": "execution_context"}


def identifier(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[AETPRVC][0-9]{3,}", value):
        raise ValueError("invalid graph identifier")
    return value


@dataclass
class RawReference:
    raw_file: str
    fragment_file: str
    fragment_id: str
    start_line: int
    end_line: int
    content_hash: str
    raw_hash: str


@dataclass
class ContextNode:
    node_id: str
    node_type: str
    source: dict[str, Any]
    content: dict[str, Any]
    metadata: dict[str, Any]
    anchors: list[str] = field(default_factory=list)
    raw_refs: list[dict[str, Any]] = field(default_factory=list)
    version: int = 1
    token_estimate: dict[str, int] = field(default_factory=dict)

    def validate(self) -> None:
        identifier(self.node_id)
        if self.node_type not in NODE_TYPES or not self.node_id.startswith(NODE_TYPES[self.node_type]):
            raise ValueError("node type/id mismatch")
        if self.metadata.get("reliability") not in RELIABILITY or self.metadata.get("validity") not in VALIDITY:
            raise ValueError("invalid reliability/validity")
        if type(self.version) is not int or self.version < 1 or not all(isinstance(self.content.get(k),str) and self.content[k].strip() for k in ("title", "summary", "search_description")):
            raise ValueError("missing node content/version")
        if not re.fullmatch(r"round_[0-9]{3,}", self.source.get("round_id", "")) or not self.source.get("report_id"):
            raise ValueError("missing provenance")
        if self.node_type != "semantic_anchor":
            if self.metadata.get("schema_version") == 2:
                from .evidence_validator import validate_experience_schema
                validate_experience_schema(self)
            else:
                role, applicable = (("auditor", "manager") if self.node_type == "audit_context" else ("executor", "auditor"))
                if self.node_type not in ROLE_TYPES.values() or self.source.get("role") != role or self.metadata.get("applicable_roles") != [applicable] or not self.raw_refs:
                    raise ValueError("invalid role/provenance")
        for anchor in self.anchors:
            if not identifier(anchor).startswith("T"):
                raise ValueError("invalid anchor")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return asdict(self)


@dataclass
class ContextEdge:
    source: str
    target: str
    relation: str
    reason: str
    evidence_refs: list[dict[str, Any]]
    confidence: float = 1.0
    validity: str = "active"

    def validate(self, nodes: dict[str, dict]) -> None:
        if self.source not in nodes or self.target not in nodes or self.source == self.target:
            raise ValueError("edge endpoint missing or self edge")
        if self.relation not in RELATIONS or not self.reason.strip() or not self.evidence_refs:
            raise ValueError("invalid relationship/provenance")
        if type(self.confidence) not in (int, float) or not 0 <= self.confidence <= 1 or self.validity not in VALIDITY:
            raise ValueError("invalid relationship confidence/validity")
        src, dst = nodes[self.source]["node_type"], nodes[self.target]["node_type"]
        if self.relation == "about" and (src == "semantic_anchor" or dst != "semantic_anchor"):
            raise ValueError("about must be context -> anchor")
        if self.relation == "verifies" and (src != "audit_context" or dst != "execution_context"):
            raise ValueError("verifies must be audit -> execution")
        if self.relation == "revalidates" and (src != "audit_context" or dst == "semantic_anchor"):
            raise ValueError("revalidates must originate in audit")
        if self.relation == "depends_on" and (src != "execution_context" or dst == "semantic_anchor"):
            raise ValueError("depends_on must originate in execution")
        if self.relation != "about" and "semantic_anchor" in (src, dst):
            raise ValueError("only about may reference anchors")
        directions = {"identifies": ({"audit_context"}, {"problem_context"}),
                      "diagnosed_by": ({"execution_context"}, {"audit_context"}),
                      "repaired_by": ({"problem_context"}, {"repair_context"}),
                      "validated_by": ({"repair_context", "execution_context", "problem_context"}, {"verification_context"}),
                      "applies_to": ({"repair_context", "verification_context"}, {"execution_context", "problem_context"})}
        if self.relation in directions and (src not in directions[self.relation][0] or dst not in directions[self.relation][1]):
            raise ValueError(f"invalid {self.relation} direction")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
