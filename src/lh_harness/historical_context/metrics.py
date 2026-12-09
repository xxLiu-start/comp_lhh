"""Keep provider usage separate from prompt estimates; never invent billed usage."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .storage import atomic_json, estimate_tokens


def provider_usage(result: Any) -> dict[str, int] | None:
    def normalized(value: Any) -> dict[str, int] | None:
        if not isinstance(value, dict):
            return None
        inp = value.get("input_tokens", value.get("prompt_tokens"))
        out = value.get("output_tokens", value.get("completion_tokens"))
        if type(inp) is int and type(out) is int:
            inp += sum(value.get(key, 0) for key in ("cache_read_input_tokens", "cache_creation_input_tokens") if type(value.get(key, 0)) is int)
            return {"input_tokens": inp, "output_tokens": out, "total_tokens": inp + out}
        return None
    direct = normalized(result.metadata.get("usage"))
    if direct:
        return direct
    usages = []
    for line in result.actions_log.splitlines():
        try:
            record = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(record, dict):
            continue
        # Codex turn.completed and Claude result contain aggregate usage. Avoid
        # counting streaming deltas and cumulative snapshots more than once.
        if record.get("type") in {"turn.completed", "result"}:
            usage = normalized(record.get("usage"))
            if usage:
                usages.append(usage)
    if not usages:
        return None
    return {key: sum(item[key] for item in usages) for key in usages[0]}


class Metrics:
    def __init__(self, path: Path):
        self.path = path
        try:
            self.records = json.loads(path.read_text())["records"]
        except FileNotFoundError:
            self.records = []

    def add(self, kind: str, **values: Any) -> None:
        self.records.append({"kind": kind, **values})
        atomic_json(self.path, self.report())

    def episode(self, kind: str, prompt: str, result: Any, elapsed: float = 0, *, purpose: str | None = None) -> None:
        from ..auditor_agent import VISIBLE_OUTPUT_KEYS
        from ..agent_logs import visible_output
        output = next((result.metadata[k] for k in VISIBLE_OUTPUT_KEYS if isinstance(result.metadata.get(k), str)), None)
        output = output if output is not None else (visible_output(result.actions_log) or result.actions_log)
        self.add(kind, estimated_input_tokens=estimate_tokens(prompt), estimated_output_tokens=estimate_tokens(output), provider_usage=provider_usage(result), elapsed_seconds=elapsed,
                 **({"purpose": purpose} if purpose is not None else {}))

    def report(self) -> dict:
        calls = [r for r in self.records if "estimated_input_tokens" in r]
        actual = [r["provider_usage"] for r in calls if r.get("provider_usage") is not None]
        by_kind = {}
        for record in calls:
            group = by_kind.setdefault(record["kind"], {"estimated_input_tokens": 0, "estimated_output_tokens": 0, "elapsed_seconds": 0.0, "provider_tokens_known": 0, "calls": 0})
            group["estimated_input_tokens"] += record["estimated_input_tokens"]
            group["estimated_output_tokens"] += record.get("estimated_output_tokens", 0)
            group["elapsed_seconds"] += record.get("elapsed_seconds", 0)
            group["provider_tokens_known"] += (record.get("provider_usage") or {}).get("total_tokens", 0)
            group["calls"] += 1
        return {"records": self.records,
            "by_kind": by_kind,
            "estimated_total_input_tokens": sum(r["estimated_input_tokens"] for r in calls),
            "estimated_total_tokens": sum(r["estimated_input_tokens"] + r.get("estimated_output_tokens", 0) for r in calls),
            "provider_total_tokens_known": sum(r["total_tokens"] for r in actual),
            "provider_usage_complete": len(actual) == len(calls),
            "provider_total_tokens": sum(r["total_tokens"] for r in actual) if len(actual) == len(calls) else None}
