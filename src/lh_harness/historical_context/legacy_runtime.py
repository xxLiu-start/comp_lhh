"""Reuse this machine's prepared baseline runtime without editing it.

Only installation, dataset/cache checks and model transport helpers are loaded
from that checkout. The TB orchestration and graph modules come from this repo.
"""
from __future__ import annotations

import importlib
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BASELINE_ROOT = ROOT.parent.parent / "LongHorizon-Harness"


def load_baseline(root: str | Path | None = None):
    baseline = Path(root or os.environ.get("LHH_BASELINE_ROOT", DEFAULT_BASELINE_ROOT)).expanduser().resolve()
    helper = baseline / "src/lh_harness/eval_inspect_tb2_original.py"
    if not helper.is_file():
        raise ValueError(f"prepared baseline helpers not found: {helper}; set --baseline-root")
    import lh_harness
    location = str(helper.parent)
    if location not in lh_harness.__path__:
        lh_harness.__path__.append(location)
    module = importlib.import_module("lh_harness.eval_inspect_tb2_original")
    if Path(module.__file__).resolve() != helper:
        raise ValueError("a different baseline runtime was already imported")
    return baseline, module
