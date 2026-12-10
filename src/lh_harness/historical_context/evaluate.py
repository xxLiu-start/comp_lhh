"""Run the existing 21-task local benchmark with optional graph history and N workers.

Reuse the prepared baseline's dataset, offline installer, verifier cache and
model checks. Never replace its scoring scripts or reinterpret its reward.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from urllib.parse import urlsplit

from .config import HistoricalContextConfig
from .legacy_runtime import ROOT, DEFAULT_BASELINE_ROOT, load_baseline


def read_tasks(path: Path) -> list[str]:
    tasks = [line.split("#", 1)[0].strip() for line in path.read_text().splitlines()]
    tasks = [task for task in tasks if task]
    if not tasks or len(set(tasks)) != len(tasks):
        raise ValueError("task list must be nonempty and contain no duplicates")
    if any(Path(task).name != task or task in {".", ".."} for task in tasks):
        raise ValueError("task list must contain task names, not paths")
    return tasks


def configure_graph(config: dict, *, tasks: list[str], dataset: Path, concurrency: int,
                    history: HistoricalContextConfig, exclude_graph_time: bool = True) -> dict:
    if type(concurrency) is not int or concurrency < 1:
        raise ValueError("--task-concurrency must be a positive integer")
    if len(config.get("agents", [])) != 1:
        raise ValueError("exactly one baseline agent is required")
    for task in tasks:
        if not (dataset / task / "task.toml").is_file():
            raise ValueError(f"task missing from the prepared dataset: {task}")
    config["n_concurrent_trials"] = concurrency
    config["datasets"] = [{"path": str(dataset), "task_names": tasks}]
    agent = config["agents"][0]
    agent["import_path"] = "historical_context_harbor_agent:GraphHistoricalHarborAgent"
    agent.setdefault("kwargs", {}).update(historical_context_options=asdict(history),
        historical_context_benchmark="terminal-bench-2.0-inspect",
        historical_context_exclude_graph_time=history.enabled and exclude_graph_time)
    if agent.get("skills"):
        raise ValueError("this evaluation preserves the baseline with no Skills")
    return config


def harbor_command(harbor, *, graph_enabled, exclude_graph_time, utility_enabled=False):
    if graph_enabled and (exclude_graph_time or utility_enabled):
        return [sys.executable, "-m", "lh_harness.historical_context.harbor_runner"]
    return [harbor]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-context", choices=("on", "off"), default="on",
                        help="on selects graph history; off runs the original LHH loop without graph calls or storage.")
    parser.add_argument("--task-concurrency", type=int, default=1, metavar="N")
    parser.add_argument("--graph-time-accounting", choices=("exclude", "wall"), default="exclude",
                        help="exclude (default): graph maintenance/retrieval do not consume task timeout; wall: original wall-clock budget. Graph overhead is always reported.")
    parser.add_argument("--task-file", type=Path, default=ROOT / "evaluation/historical_context_21_tasks.txt")
    parser.add_argument("--baseline-root", type=Path, default=DEFAULT_BASELINE_ROOT)
    parser.add_argument("--dataset-output", "--tasks-dir", type=Path)
    parser.add_argument("--config", type=Path, help="Existing local baseline YAML; model/sampling/timeouts are retained.")
    parser.add_argument("--history-config", type=Path, default=ROOT / "configs/historical_context.toml")
    parser.add_argument('--history-context-window', type=int, help='Actual serving window; otherwise use the verified endpoint context_length, never a guessed default.')
    parser.add_argument('--history-tokenizer', type=Path, help='Local tokenizer.json matching the configured role model; otherwise discover it from its actual local model path.')
    parser.add_argument('--history-retrieval-timeout', type=int, help='Graph-only per-session and backend timeout override in seconds; does not change any task-role budget.')
    parser.add_argument('--history-maintenance-timeout', type=int, help='Graph-only construction/backend timeout override in seconds; does not change any task-role budget.')
    parser.add_argument("--history-root", type=Path, default=ROOT / "runtime/historical_context")
    parser.add_argument("--jobs-dir", type=Path, default=ROOT / "output/historical-context-21")
    parser.add_argument("--job-name")
    parser.add_argument("--base-url")
    parser.add_argument("--auth-scheme", choices=("none", "bearer", "x-api-key"), default=os.getenv("LLH_LOCAL_AUTH_SCHEME", "none"))
    parser.add_argument("--api-key-env")
    parser.add_argument("--offline-claude-binary", type=Path)
    parser.add_argument("--verifier-runtime", type=Path)
    parser.add_argument("--print-config", action="store_true", help="Validate Harbor config and local caches; no model calls or task containers.")
    parser.add_argument("--dry-run", action="store_true", help="Print the launch plan without cache, model or Docker probes.")
    args = parser.parse_args(argv)
    try:
        if args.task_concurrency < 1:
            raise ValueError("--task-concurrency must be positive")
        baseline, helpers = load_baseline(args.baseline_root)
        dataset = (args.dataset_output or baseline / "eval/TB-harness/datasets/a-evolve-tb20-harbor").resolve()
        source_config = args.config or baseline / "evaluation/original_harness_a_evolve_tb20_qwen27b.local.yaml"
        tasks = read_tasks(args.task_file)
        config = helpers.resolved_config(source_config, dataset)
        history = replace(HistoricalContextConfig.load(args.history_config), enabled=args.historical_context == "on", root=str(args.history_root.resolve()))
        if args.history_context_window is not None:
            history=replace(history,context_window=args.history_context_window)
        if args.history_retrieval_timeout is not None:
            history=replace(history,active_timeout_seconds=args.history_retrieval_timeout,retrieval_timeout_seconds=args.history_retrieval_timeout)
        if args.history_maintenance_timeout is not None:
            history=replace(history,maintenance_timeout_seconds=args.history_maintenance_timeout)
        tokenizer = args.history_tokenizer or Path(config['agents'][0].get('model_name',''))/'tokenizer.json'
        if args.history_tokenizer or tokenizer.is_file():
            history=replace(history,tokenizer_path=str(tokenizer.resolve()))
        exclude_graph_time = args.graph_time_accounting == "exclude"
        configure_graph(config, tasks=tasks, dataset=dataset, concurrency=args.task_concurrency, history=history,
                        exclude_graph_time=exclude_graph_time)
        config["jobs_dir"] = str(args.jobs_dir.resolve())
        prefix = "graph" if history.enabled else "original"
        config["job_name"] = args.job_name or f"{prefix}-21-{uuid.uuid4().hex[:12]}"
        env = dict(os.environ)
        env["LHH_BASELINE_ROOT"] = str(baseline)
        env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), str(ROOT / "eval/TB-harness/Harness/src"), env.get("PYTHONPATH", "")])
        if args.base_url:
            env["LLH_LOCAL_BASE_URL"] = args.base_url
        if args.dry_run:
            print(json.dumps({"benchmark_started": False, "task_count": len(tasks), "tasks": tasks,
                "task_concurrency": args.task_concurrency, "graph_enabled": history.enabled, "history_root": history.root,
                "time_accounting": "exclude_graph" if history.enabled and exclude_graph_time else "wall",
                "dataset": str(dataset), "baseline_runtime": str(baseline), "config": config}, indent=2, ensure_ascii=False))
            return 0
        key, credential_source = helpers.configure_auth(env, config, args.auth_scheme, args.api_key_env)
        verifier_root = args.verifier_runtime or helpers.verifier_runtime.DEFAULT_ROOT
        # Preserve the exact baseline cache checks, offline install and grading
        # bootstrap. Only the agent import and history kwargs are substituted.
        installation = helpers.configure_installation(config, env, args.offline_claude_binary)
        verifier = helpers.verifier_runtime.configure(config, env, dataset, tasks, verifier_root)
        configure_graph(config, tasks=tasks, dataset=dataset, concurrency=args.task_concurrency, history=history,
                        exclude_graph_time=exclude_graph_time)
        harbor = str(Path(sys.executable).with_name("harbor"))
        if not Path(harbor).is_file():
            raise ValueError("Harbor is unavailable; use the terminal-bench-2-1 Python environment")
        launcher = harbor_command(harbor, graph_enabled=history.enabled, exclude_graph_time=exclude_graph_time, utility_enabled=history.utility_auditor)
        if args.print_config:
            import tempfile
            with tempfile.TemporaryDirectory(prefix="lhh-graph-config-") as temporary:
                path = Path(temporary) / "config.yaml"
                helpers.write_runtime_config(config, path)
                return subprocess.run([*launcher, "run", "-c", str(path), "--print-config"], env=env, cwd=ROOT, check=False).returncode
        url = helpers.model_url(env)
        needs_image = bool(set(tasks) & {"code-from-image", "video-processing"})
        profile = helpers.endpoint_profile(config, require_image=needs_image)
        check = helpers.check_endpoint(url, "claude_code", config["agents"][0]["model_name"], profile,
                                       api_key=key, auth_scheme=args.auth_scheme)
        if history.version == 'v2' and history.context_window is None and type(check.get('context_length')) is int:
            history=replace(history,context_window=check['context_length'])
            configure_graph(config,tasks=tasks,dataset=dataset,concurrency=args.task_concurrency,history=history,exclude_graph_time=exclude_graph_time)
        host = urlsplit(url).hostname
        env["ANTHROPIC_BASE_URL"] = url
        env["NO_PROXY"] = env["no_proxy"] = ",".join(filter(None, [env.get("NO_PROXY"), "127.0.0.1", "localhost", host]))
        from lh_harness.model_runtime import Monitor, check_docker
        import tomllib
        image = tomllib.loads((dataset / tasks[0] / "task.toml").read_text())["environment"]["docker_image"]
        docker_check = check_docker(url, config["agents"][0]["model_name"], profile, image, verifier_root,
                                   api_key=key, auth_scheme=args.auth_scheme)
        args.jobs_dir.mkdir(parents=True, exist_ok=True)
        path = args.jobs_dir / f'{config["job_name"]}.config.yaml'
        helpers.write_runtime_config(config, path)
        manifest = {"benchmark": "Terminal-Bench 2.0 / Inspect adapted", "selected_tasks": tasks,
            "task_concurrency": args.task_concurrency, "graph_enabled": history.enabled, "history_root": history.root,
            "baseline_runtime": str(baseline), "installation": installation, "verifier_runtime": verifier,
            "model_endpoint_check": check, "docker_model_check": docker_check,
            "time_accounting": "exclude_graph" if history.enabled and exclude_graph_time else "wall",
            "standard_wall_clock_timeout": not (history.enabled and exclude_graph_time),
            'historical_context_features': asdict(history),
            "credential_source": credential_source, "scoring_scripts_modified": False}
        path.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        command = [*launcher, "run", "-c", str(path), "--allow-agent-host", host]
        monitor = Monitor(url, config["agents"][0]["model_name"], api_key=key, auth_scheme=args.auth_scheme)
        print(f"Historical context={args.historical_context}; {len(tasks)} tasks; concurrency={args.task_concurrency}; job={config['job_name']}", flush=True)
        return helpers.verifier_runtime.run_harbor(command, env, ROOT, args.jobs_dir.resolve() / config["job_name"], model_monitor=monitor)
    except subprocess.CalledProcessError as exc:
        # The prepared verifier captures Docker stderr. str(exc) discards it
        # and lists all 21 images, hiding the actionable cause of a failed
        # preflight (permissions, daemon connectivity, or a missing image).
        command = exc.cmd
        if isinstance(command, (list, tuple)) and list(command[:3]) == ["docker", "image", "inspect"]:
            print(f"Evaluation not started: Docker image preflight failed (exit {exc.returncode}); no benchmark trials started.", file=sys.stderr)
            detail = exc.stderr
            if isinstance(detail, bytes):
                detail = detail.decode("utf-8", errors="replace")
            if detail and detail.strip():
                print(detail.strip(), file=sys.stderr)
            else:
                print("Docker returned no diagnostic stderr. Run docker info and docker image inspect for the required task images in the same shell.", file=sys.stderr)
            print("Check Docker access and cached task images in the same shell: docker info; docker context show. No images or verifier checks were skipped.", file=sys.stderr)
        else:
            print(f"Evaluation not started: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Evaluation not started: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
