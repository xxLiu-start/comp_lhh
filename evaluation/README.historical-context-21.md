# Original LHH 与 Final Context Graph V3 对比评估

本分支只保留两种正式运行模式：
1. Original LHH：原始三角色流程、原始执行时间预算和原始评分，不启用图。
2. Final Context Graph V3：完整上下文独立归档，图中只保存摘要、元数据和原文引用；LLM 选择摘要节点，必要时按需读取原文。

V3 不再运行六组 V2 消融；六组配置和 V2 消融启动脚本已从此分支移除。

## 运行

```bash
N=3
bash evaluation/run_historical_context_comparison_21.sh \
  --task-concurrency "$N" \
  --base-url http://172.17.0.1:8010/v1
```

对比脚本先运行 Original LHH，再运行 Final Context Graph。两组沿用相同任务清单、模型配置、采样配置、原角色预算和评分实现。

单独运行原始版：
```bash
bash evaluation/run_historical_context_21.sh --historical-context off --task-concurrency 3 --base-url http://172.17.0.1:8010/v1
```

单独运行图版本：
```bash
bash evaluation/run_historical_context_21.sh --historical-context on --task-concurrency 3 --base-url http://172.17.0.1:8010/v1
```

## Hybrid safety and maintenance optimization

The optimized V3 path keeps raw reports and tool traces as the source of truth.
Only Executor and Auditor outputs/tool traces are indexed as reusable graph
context; Manager outputs and role input prompts remain archived for provenance
but are not converted into graph nodes.

V3 uses strict graph-only historical retrieval. The first round, when no
earlier trajectory exists, proceeds normally without historical graph context.
Once earlier trajectories exist, the role must retrieve at least one usable
graph node. If the graph has no candidates, the selector rejects every candidate,
selected raw evidence is unavailable, or no selected node fits the role prompt
budget, V3 raises `GraphRetrievalError` and stops the task. It never falls back
to the original unindexed history. The error is propagated through role context
assembly so the benchmark trial is marked as failed rather than silently
continuing with incomplete historical context.

Each selected node is presented to the LLM with its summary first. The LLM can
choose summary-only use or request the exact archived raw trajectory fragment
when concrete commands, sequence, or evidence are required. The final role
context contains only selected summaries and explicitly expanded raw fragments.

Graph ingestion uses larger chunks and batches to reduce per-chunk LLM calls.
These are efficiency-oriented defaults, not benchmark-validated optima. The
original benchmark evaluator, scoring path, role execution budgets and task
list remain unchanged.

## V3 图机制
- Manager、Executor、Auditor 的输出和工具轨迹均独立归档。
- 原始内容保存在 raw/，图节点只保存摘要、关键词、角色、轮次和原文引用。
- SQLite 倒排索引只检索局部候选节点；LLM 不会接收整张图。
- 新上下文按分块增量构建；节点和关系只增量写入，不进行每轮全图物化。
- 节点选择动作：SKIP、SUMMARY、EXPAND、EXPLORE。
- EXPAND 只读取该节点引用的原文片段；EXPLORE 最多查看一跳邻居。
- 检索失败、候选为空、原文校验失败或预算不允许注入时，不回退到原始历史；只保留当前任务必需指令、状态、契约和当前轮审计信息。
- 当前任务 Mandatory Context 不由图裁剪，历史图不能替代当前 Auditor 的独立验证。

## 时间与成本
Final Context Graph 固定排除图初始化、维护、摘要生成、索引更新、节点选择、关联探索和原文读取的任务预算计时。图模型调用仍有独立 900 秒保护上限；这不是 Agent 任务执行预算。

图时间不会从成本统计中消失：graph_time.json 记录墙钟、图维护时间、检索时间和任务有效执行时间；图模型 Provider Token 计入总用量；端到端时间仍包括图开销。图版可能实际运行更久，必须同时报告 Agent 执行时间、端到端时间和总 Token。

## 结果检查
每个 trial 的历史上下文根目录：
```text
runtime/historical_context/{benchmark}/{task_id}/{trial_id}/
  raw/                         # 完整原始上下文
  context_graph_v3/
    context_graph.sqlite3      # 节点、关系、倒排索引和来源状态
  metrics.json                 # 图调用与注入指标
```

检查完整链路：created_node_ids -> candidate_node_ids -> selected_node_ids -> expanded_node_ids -> injected_node_ids。无候选或读取失败时，injected_node_ids 必须为空，历史注入 Token 为 0。

## 验证边界
代码修改后仍需在目标 Linux / Harbor / Docker 环境执行单题真实模型验证，再执行完整 21 题配对评估。代码写入成功、单元测试、模拟模型和配置预检都不能替代真实 Benchmark 结果。

## 单题端到端验收（Final Context Graph V3）

先用单题检查真实模型、图构建、图检索、原文展开、Prompt 注入和评分链路：

```bash
bash evaluation/run_context_graph_v3_single_task.sh \
  --task-concurrency 1 \
  --base-url http://172.17.0.1:8010/v1 \
  --history-maintenance-timeout 900 \
  --history-retrieval-timeout 900
```

默认测试 `portfolio-optimization`。可通过 `LHH_V3_SMOKE_TASK=code-from-image` 更换题目，通过 `LHH_V3_SMOKE_OUTPUT=/absolute/path` 指定输出目录。该脚本只运行图版单题；原始版对照仍由 `run_historical_context_comparison_21.sh` 执行。

单题结束后，先检查 trial 的 `graph_time.json`、图根目录的 `metrics.json` 和 `context_graph_v3/context_graph.sqlite3`。至少确认 Manager、Executor、Auditor 的输入/输出归档、节点创建、节点选择、原文展开和实际注入记录。若图候选为空或原文校验失败，历史注入必须为 0；不得用原始历史轨迹兜底。

本脚本需要在已经启动 Qwen 服务、可访问 Docker daemon 且 21 题基线数据/镜像已准备好的 Linux 环境运行。GitHub Actions 的 V3 smoke test 使用模拟 LLM，不会连接你的 Qwen 服务或运行 Terminal-Bench 容器。
