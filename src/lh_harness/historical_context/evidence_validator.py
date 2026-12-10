"""Mechanical provenance validation; semantic entailment remains an LLM judgment."""
from __future__ import annotations

EXPERIENCE_FIELDS = {
    "execution_context": {"task_description": str, "problem": str, "objective": str, "action": list, "observation": list, "outcome": str, "failure_cause": list, "successful_procedure": list, "applicability_conditions": list, "limitations": list},
    "audit_context": {"verified_claims": list, "rejected_claims": list, "unresolved_issues": list, "root_cause": list, "required_correction": list, "verification_method": list, "independent_evidence": list, "audit_status": str},
    "problem_context": {"problem_description": str, "symptoms": list, "root_cause": list, "trigger_conditions": list, "affected_components": list},
    "repair_context": {"problem_id": str, "repair_strategy": str, "operations": list, "preconditions": list, "applicability": list, "limitations": list, "outcome": str},
    "verification_context": {"verification_target": str, "verification_method": list, "expected_result": str, "observed_result": str, "verification_status": str, "independent_evidence": list},
}


def validate_experience_schema(node):
    if node.source.get("role") not in {"executor", "auditor"} or not node.raw_refs:
        raise ValueError("experience requires report provenance")
    if node.node_type == "audit_context" and node.source["role"] != "auditor":
        raise ValueError("audit nodes require an auditor source")
    if node.node_type == "execution_context" and node.source["role"] != "executor":
        raise ValueError("execution nodes require an executor source")
    if node.metadata.get("applicable_roles") != ["manager", "auditor"]:
        raise ValueError("invalid V2 role declaration")
    details = node.content.get("details", {})
    experience = details.get("experience")
    fields = EXPERIENCE_FIELDS[node.node_type]
    if not isinstance(experience, dict) or set(experience) != set(fields):
        raise ValueError("experience schema fields mismatch")
    for name, kind in fields.items():
        value = experience[name]
        if not isinstance(value, kind) or (kind is list and not all(isinstance(v, str) for v in value)):
            raise ValueError(f"invalid experience field: {name}")
    for field in ("created_at", "updated_at", "modification_reason", "reliability_history"):
        if not node.metadata.get(field):
            raise ValueError("missing experience version provenance")
    if not isinstance(details.get("fact_bindings"), list) or not details["fact_bindings"]:
        raise ValueError("facts need evidence bindings")


def validate_node_evidence(archive, node):
    fragments = [archive.resolve(ref) for ref in node.raw_refs]
    details = node.content["details"]
    required = {"summary"}
    proof=details.get('independent_evidence','')
    exact_proof=any(isinstance(proof,str) and proof in f for f in fragments) if proof else False
    if proof and not details['experience'].get('independent_evidence') and (not exact_proof or any(f.get('field')=='independent_evidence' for f in details['fact_bindings'])):
        required.add('independent_evidence')
    if details.get("operational_insight"):
        required.add("operational_insight")
    required.update('experience.' + k for k, v in details['experience'].items() if v)
    fields = set()
    for fact in details["fact_bindings"]:
        field, indexes = fact.get("field"), fact.get("evidence_indexes")
        if field not in required or not isinstance(indexes, list) or not indexes or any(type(i) is not int or not 0 <= i < len(fragments) for i in indexes):
            raise ValueError("invalid fact evidence binding")
        fields.add(field)
    if fields != required:
        raise ValueError(f"all populated facts must have source evidence; missing bindings: {sorted(required-fields)}")
    if proof:
        independently_bound=bool(details['experience'].get('independent_evidence')) and any(
            fact['field']=='experience.independent_evidence' for fact in details['fact_bindings'])
        independently_bound=independently_bound or any(fact['field']=='independent_evidence' for fact in details['fact_bindings'])
        # V2 independent evidence may be semantic descriptions/citations, just
        # like Summary, provided the independent-evidence field is explicitly
        # bound to readable auditor lines. Preserve exact-quote compatibility.
        if node.source['role']!='auditor' or (not independently_bound and not any(isinstance(proof,str) and proof in f for f in fragments)):
            raise ValueError('independent evidence requires an auditor fact binding or exact source quote')
    # References prove traceability, not logical entailment. Never upgrade an
    # executor self-report solely because it carries valid hashes.
    if node.metadata["reliability"] == "verified" and node.source["role"] == "auditor" and not proof:
        raise ValueError("verified experience needs independent evidence")
