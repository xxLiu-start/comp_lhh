# Original LHH 与 Graph Context V4 对比评估

本分支只保留两种正式运行模式：
1. Original LHH：原始三角色流程、原始执行时间预算和原始评分，不启用图。
2. Graph Context V4：完整上下文独立归档，图中只保存摘要、元数据和原文引用；LLM 选择摘要节点，必要时按需读取原文。

V4 不再运行六组 V2 消融；六组配置和 V2 消融启动脚本已从此分支移除。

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

## Graph Context V4：构建完整性与主动检索

V4 保留原始轨迹归档，并将历史上下文组织为两层图节点：
- Episode Root：每个非空 Executor/Auditor 历史来源必须具有一个任务级摘要根节点。
- Experience Nodes：按语义块提取状态、动作、观察、错误、修复、产物和验证经验；每个节点绑定精确的原始行区间。
- Root 通过 `CONTAINS` 关系连接本来源的 Experience Nodes。图数据库只保存摘要、元数据、索引、关系和原始证据引用，不把完整轨迹复制到节点摘要字段。

### 构建完整性（V4.1）
- Source Manifest 记录角色、轮次、原始文件哈希、预期 Chunk 数、完成 Chunk 数、Root ID 和构建状态。
- 每个 Chunk 必须进入 `done` 或带原因的 `skipped` 终态；失败 Chunk 会按配置重试。
- 即使所有 Chunk 都是无价值日志而被跳过，也必须基于完整来源生成 Episode Root。
- Source 只有在 Root、Chunk 状态、倒排索引和原始引用校验通过后才标记为 `ready`。
- 中断或旧版 V3 的未完成 Source 会在角色消费历史之前尝试重建；重建仍失败则抛出 `GraphConstructionError`，任务停止。

### 多路召回与 LLM 导航（V4.2–V4.3）
- LLM 根据当前任务生成多个检索方向。
- SQLite BM25 对节点标题、摘要、搜索描述和关键词进行角色范围内召回。
- 可选 OpenAI-compatible Embedding endpoint 提供语义向量召回；只有显式配置 embedding URL/model 时才启用，不假设 Qwen Chat endpoint 一定提供 embeddings。
- Episode Root 是图内召回的最后入口；LLM 可以从 Root 沿 `CONTAINS` 关系进入 Experience 子图。
- LLM 查看节点摘要后决定 `SUMMARY`、`EXPAND` 或 `EXPLORE`，最多进行 2 跳有界关系导航（节点数有硬上限）。展开只读取所选节点的原始片段；不把整份来源轨迹默认注入上下文。

### 角色权限
- Manager 只检索此前轮次的 Auditor 来源（round < current）。
- Auditor 只检索 Executor 来源，并可在当前轮 Executor 输出归档后检索同轮来源（round <= current）。
- 角色过滤在 SQLite 查询和邻居遍历代码中执行，不仅依赖 Prompt 声明。
- 当前任务 Mandatory Context 和当前轮独立审计仍由原始 Harness 逻辑负责，不可被历史图覆盖。

### 严格失败规则
- 第一轮 Manager 没有此前 Auditor 来源时正常执行；第一轮 Auditor 在当前 Executor 输出归档后仍可检索同轮 Executor 经验。
- 已有对应角色的历史来源但 Source 未达到 Graph Ready：尝试修复；修复失败抛出 `GraphConstructionError`。
- 已有 ready 来源但多路召回和 Episode Root 检索仍无法提供节点：抛出 `GraphRetrievalError`。
- LLM 选择不到可用节点、原始证据损坏或所选上下文无法满足预算：抛出 `GraphRetrievalError`。
- 不回退到未索引的原始历史上下文。

### 可选语义检索配置
在 `configs/historical_context.toml` 的 `[historical_context.context_graph]` 中配置真实的 OpenAI-compatible Embeddings endpoint：

```toml
semantic_search = true
embedding_base_url = "http://your-embedding-service/v1"
embedding_model = "your-embedding-model"
embedding_api_key_env = "OPENAI_API_KEY"
embedding_batch_size = 32
max_navigation_hops = 2
max_navigation_nodes = 32
```

如果当前模型服务只提供 Chat Completions 而没有 Embeddings API，保持 `semantic_search = false`。此时仍使用 LLM 查询扩展、BM25、Episode Root 和关系导航；不要把 Chat 模型地址误认为 Embeddings endpoint。

原始 Benchmark 任务清单、评分器、角色执行流程和任务预算均不修改。

## 时间与成本
Graph Context V4 固定排除图初始化、维护、摘要生成、索引更新、节点选择、关联探索和原文读取的任务预算计时。图模型调用仍有独立 900 秒保护上限；这不是 Agent 任务执行预算。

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

## 单题端到端验收（Graph Context V4）

先用单题检查真实模型、图构建、图检索、原文展开、Prompt 注入和评分链路：

```bash
bash evaluation/run_context_graph_v4_single_task.sh \
  --task-concurrency 1 \
  --base-url http://172.17.0.1:8010/v1 \
  --history-maintenance-timeout 900 \
  --history-retrieval-timeout 900
```

默认测试 `portfolio-optimization`。可通过 `LHH_V4_SMOKE_TASK=code-from-image` 更换题目，通过 `LHH_V4_SMOKE_OUTPUT=/absolute/path` 指定输出目录。该脚本只运行图版单题；原始版对照仍由 `run_historical_context_comparison_21.sh` 执行。

单题结束后，先检查 trial 的 `graph_time.json`、图根目录的 `metrics.json` 和 `context_graph_v3/context_graph.sqlite3`。至少确认 Manager、Executor、Auditor 的输入/输出归档、节点创建、节点选择、原文展开和实际注入记录。若图候选为空或原文校验失败，历史注入必须为 0；不得用原始历史轨迹兜底。

本脚本需要在已经启动 Qwen 服务、可访问 Docker daemon 且 21 题基线数据/镜像已准备好的 Linux 环境运行。GitHub Actions 的 V4 smoke test 使用模拟 LLM，不会连接你的 Qwen 服务或运行 Terminal-Bench 容器。
