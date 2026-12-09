# Historical Context Graph：实现、验证与使用

本功能接入 `src/lh_harness` 主包，默认关闭。只替换 Manager/Auditor 的可选历史输入；固定角色 Prompt、Executor 最小任务包、任务状态维护、任务契约、任务路由、完成门控、Reward 和 Benchmark 数据均未改动。

**当前验证结论：历史输入减少，短任务的总估算 Token 成本上升。尚未证明真实 Benchmark 成功率或总计费成本改善。**

## 1. 原始调用链与实际差异

| 检查项 | 实际位置及行为 |
| --- | --- |
| 运行入口、模型配置 | `cli._run_command` 预留真实 Run ID，构建 `HarnessConfig` 和各角色适配器；`build_role_agent` 按原有角色配置继承 agent/model/reasoning_effort |
| 调度入口 | `manager.run → _run_impl`，全部角色沿用异步 `AgentAdapter.run_episode`；没有独立的 Executor 类 |
| Manager 输入 | `build_role_manager_prompt → format_verified_intermediate_context(rounds)`；原来将历轮审计报告及对应子任务放入历史区，受字符上限裁剪 |
| Manager 输出 | `_visible_output → extract_role_manager_plan_text → extract_role_task_state / extract_role_task_contract / extract_related_report_refs`，再解析路由 |
| 状态与契约 | 循环中的 `current_task_state/current_task_contract`；持久化到 `ManagedRound`、`rounds.jsonl`、每轮 `task_state.txt/task_contract.txt`；resume 从原账本重建 |
| Executor 输入 | `build_role_executor_prompt` 接收原始任务、当前计划、状态、契约、边界、workspace，以及 Manager 明确引用轮次的审计报告；本次未改它的函数、字段或调用参数 |
| Executor 输出 | `_run_role_episode → _save_role_result → _visible_output`；当前输出传入 Auditor |
| Auditor 输入 | `build_role_auditor_prompt` 接收当前任务、状态、契约、完整计划、当前执行输出、被引用审计报告及独立证据要求 |
| Auditor 回传 | `_auditor_report_with_format_repair → audit_report_from_episode_result/parse_audit_report → ManagedRound.auditor_report → 下一轮 Manager` |
| 完成控制 | `_latest_auditor_is_clean_complete` 仍从原轮次账本判断 complete/clean/aligned；图节点不参与成功判定 |
| 原始产物 | 宿主机 `log_dir/role_orchestration/rounds/round_NNN/` 保存输入、角色输出、metadata、raw trajectory；各角色 episode 目录保存 agent.log/chat.jsonl 等；远程 harness 目录是镜像 |
| 后端 | Codex、Claude Code、DeepSeek Harness、OpenCode，统一 `AgentAdapter`，返回 `EpisodeResult`；此前没有统一的任务总 Token 汇总接口 |
| Task/Run 身份 | CLI 已有预留 Run ID；主包原来没有统一 Benchmark Task ID，新增显式配置字段，禁止为非 standalone 的 benchmark 静默生成 Task ID |

两个需要适配的原始行为：

1. Auditor **原来没有累积所有历史 Executor 报告**，其可选背景是 Manager 引用的历史审计报告。开启 Auditor 图检索后，这个可选区改为空，由选中的历史 Execution 节点补充；关闭该角色检索时保留原背景。
2. 当前 Executor 报告原来有 24,000 字符上限；Auditor 解析报告还有约 2,500 字符的压缩。图功能开启时，当前 Executor 报告全文进入 Auditor。图维护使用另存的 Auditor 原始全文，原有报告解析和完成门控继续处理原来的结果。总开关关闭时保留原来的两个上限。

`eval/TB-harness/Harness`、`eval/OSWorldv2-harness/cua-harness`、`eval/WeaveBench-harness/cua-harness` 是独立旧版实现，不导入主包 `manager.py`。基础实现没有自动替换它们。后续新增了 TB 的显式历史图接入及 21 题并发入口，见 `evaluation/README.historical-context-21.md`；旧启动脚本仍保持默认关闭。

## 2. 新增模块与修改文件

模块在 `src/lh_harness/historical_context/`，按现有小型 Python 包的方式合并职责，避免为每个步骤建立空壳文件：

| 文件 | 职责 |
| --- | --- |
| `schema.py` | `ContextNode`、`ContextEdge`、`RawReference`、角色白名单、八类关系及验证 |
| `storage.py` | `FileStore`、`RawArchive`、不可覆盖原文、行索引、Hash、节点版本、文件锁、原子提交、索引重建 |
| `maintenance.py` | `GraphMaintainer`、增量提取、Anchor 创建/复用/别名、去重、关系与可信状态更新 |
| `retrieval.py` | `RoleAwareContextSelector`、Query、Anchor/候选召回、有限双向扩展、LLM 选择、读取升级与预算压缩 |
| `assembly.py` | `ContextAssembler`、最新权威审计控制信息、历史边界、去重与动态历史预算 |
| `backend.py` | 复用原适配器/模型/认证的 JSON 调用，不增加模型服务或依赖 |
| `config.py` | 独立配置加载、类型与白名单验证 |
| `metrics.py` | 各角色、图维护、检索的用量和耗时；真实 usage 与估算分开 |
| `context_manager.py` | `HistoricalContextGraph` 生命周期、归档、接入、完整性检查和失败回退 |
| `__init__.py` | 公共接口 |

修改现有文件：

- `src/lh_harness/manager.py`：外挂式生命周期钩子、Manager/Auditor 历史组装、当前 Executor 全文保留、额外用量统计。
- `src/lh_harness/role_prompts.py`：只给 Manager 构建器增加默认不生效的历史覆盖参数和最新门控参数；固定 Prompt catalog 未改。
- `src/lh_harness/types.py`：增加独立配置、benchmark_name、benchmark_task_id、run_id。
- `src/lh_harness/cli.py`：独立配置入口、真实 Run ID 传递、复用 CLI Auditor 配置构建图处理适配器。
- `.gitignore`：忽略默认持久化目录。

其他新增文件：`configs/historical_context.toml`、`tests/historical_context/test_storage.py`、`test_maintenance_retrieval.py`、`test_integration.py`，本说明和 `historical_context_hash_metrics.json`。后续新增 TB 的 `historical_context_bridge.py`、`historical_context_harbor_agent.py`，历史图模块的 `evaluate.py/legacy_runtime.py`，21 题启动脚本/清单/说明，以及 `test_tb_evaluation.py`。

没有修改 `prompt_texts.py`、Executor Prompt、Benchmark 评估器、评分、Reward、数据集或任务内容。后续 TB 接入仅为原 orchestrator 增加默认关闭的历史钩子，并为其 Prompt 构建器增加可选历史参数，固定 Prompt 文本保持不变。

## 3. 节点、边与文件布局

统一节点字段：`node_id/node_type/source/content/metadata/anchors/raw_refs/version/token_estimate`。A/E/T 前缀分别表示审计片段、执行片段、语义主题，ID 由程序分配。来源含角色、真实轮次及归档报告路径；摘要、检索描述、适用角色、reliability、validity 均经过验证。

reliability 支持 claimed、verified、disputed、invalid、unknown；validity 支持 active、superseded、disputed、invalid。Executor 新节点不会由其自述直接获得 verified。只有新 Auditor 节点的独立证据及定向 verifies/revalidates 关系可以提升执行事实可信状态。supersedes 保留旧版本并将目标标记过期；contradicts 保留双方并标记 disputed。

边保存 `source/target/relation/reason/evidence_refs`，以 `(source,target,relation)` 去重，支持同一对节点具有多种关系。about 是 Context→Anchor，verifies 是 Audit→Execution，depends_on 从 Execution 出发，revalidates 从新 Audit 出发；supports、supersedes 保留源方向；contradicts 和 related_to 用一条记录保存，双向检索。程序不会因为轮次相邻自动建边。

```text
runtime/historical_context/{benchmark}/{task_id}/{run_id}/
  graph/
    snapshot.json                 # 原子提交点与索引恢复依据
    manifest.json
    nodes/A001.json, E001.json, ...
    anchors/T001.json, ...
    versions/E001.v1.json, ...     # 有证据价值的旧节点版本
    edges.jsonl
    incoming_index.json
    outgoing_index.json
    semantic_index.json
    graph_history.jsonl
    .lock
  raw/round_001/
    manager_output.md
    executor_original_output.md   # 未 strip 的原始可见输出
    executor_output.md            # 原 Harness 实际传给 Auditor 的执行报告
    auditor_original_output.md    # 未经原解析器压缩的可见输出
    auditor_report.md             # Harness 解析后的权威控制报告
    manager_tool_trace.jsonl
    executor_tool_trace.jsonl
    auditor_tool_trace.jsonl
  fragments/A001.{hash16}.md
  fragments/E001.{hash16}.md
  metrics.json
```

原文以 O_EXCL 创建并 fsync，重复保存只允许内容完全相同，摘要没有写回原文的接口。路径拒绝越界和符号链接。节点引用例如：

```json
{
  "raw_file": "raw/round_002/auditor_original_output.md",
  "fragment_file": "fragments/A006.d9194daaa7a4115a.md",
  "fragment_id": "A006_source",
  "start_line": 5,
  "end_line": 5,
  "content_hash": "d9194daaa7a4115acffec6b35e078c22cf84e743df723b68709cff3bd1f0c41c",
  "raw_hash": "dfb55c26f21b6b89dc7712e586990e88510822e485959807165d88d0981deef1"
}
```

上面的引用来自哈希 fixture 的真实 A006 节点；Hash 由程序计算，不由 LLM 填写。片段文件带 Hash，避免失败事务留下的片段阻止后续合法节点创建。

L1 从节点读 Summary；L2 返回经过校验的 Markdown 片段；L3 返回原文的对应行；显式 `full_raw` 才返回完整报告。读取会检查原文整体及片段 Hash。即使只注入 Summary，也验证其来源仍然存在且未改变；这项磁盘完整性校验不会把原文交给模型。缺失、损坏或越界引用会触发回退，不会生成详细证据。

FileStore 使用 flock 单写入者。提交前验证整个操作集合，使用原子 snapshot 替换作为提交点，再物化节点、版本、边及索引。提交点前失败保留原状态；提交点后物化失败，下次打开或 `rebuild_indexes()` 从快照恢复；快照丢失时，可从节点、边、版本文件和更新日志重建。LLM 提取期间发生并发提交时，revision 校验拒绝过期操作。当前方案会重写快照和物化文件，适合第一版规模；不是大型图的增量存储引擎。

## 4. LLM 维护与检索流程

维护步骤：

1. 先保存原始报告和完整返回轨迹。
2. 从新增报告的词项召回有限旧片段及 Anchor，默认最多 48 个旧片段、64 个 Anchor；不传旧轮次原始报告，不让 LLM 重写整个图。
3. LLM 返回 `fragments` 和 `relations` 操作，包含语义片段、行范围、Summary、Search Description、主题/别名、关系理由及逐字证据。
4. 程序分配 ID，校验引用和原文范围，提取 Details，创建/复用 Anchor，去重并构建 about 边。
5. 验证其他关系方向、端点、来源证据和可信状态；通过整批验证后提交。

为防止模型补充不存在的事实，第一版 **Summary 必须是对应原文中的连续摘录**，Details 是真实原文片段，不接受自由生成的详细事实。LLM 仍负责语义拆分、摘要片段选择、检索描述、主题、关系、选择和读取粒度；这不是关键词自动摘要。无法确认的审计事实保留 unknown；未通过完整性门控的审计不能为执行节点背书。

角色调用前：

1. LLM 根据当前角色、任务、契约、状态及必要当前报告生成查询、主题、缺失证据、Mandatory 已含信息和关系类型。
2. 用关键词、标签、Anchor 别名及中文二元词项召回主题；没有新增 Embedding 服务或数据库。
3. 召回相关片段，沿指定关系查询入边和出边，默认一跳、最多两跳，并限制总候选数。按语义召回，不按轮次走历史。
4. 把候选的 ID、摘要、检索描述、来源角色/轮次、可信/有效状态、Anchor、关系路径和 Token 估算交给 LLM。选择阶段复用 Query 识别的 Mandatory 已含信息，避免重复发送整段固定 Prompt。
5. LLM 可返回空集合；每个选中节点必须有读取级别及理由。`raw_requests` 可以升级选中节点。
6. 校验角色白名单、来源 Hash、过期状态，与完整 Mandatory Context 和其他节点去重。
7. 将**完整序列化的历史块（含出处和边界）**纳入预算；超限先降为 Summary、请求 LLM 精简，最后丢弃超限可选条目。不会裁剪 Mandatory Context。

检索阶段允许经过另一类节点追溯关系，最终 Manager 只能注入 A 节点，Auditor 只能注入 E 节点。已 superseded/invalid 的历史不作为当前有效信息注入；disputed 会显式标注。历史执行记录始终带可信状态，并明确不能作为当前独立审计证据。

## 5. 三角色输入对比

| 角色 | 原来 | 开启对应图检索后 |
| --- | --- | --- |
| Manager | 原固定 Prompt、原任务/状态/契约/反馈/预算 + 累积历史审计区 | 相同必需字段 + 最新权威审计控制信息 + 所选历史 Audit 片段 |
| Executor | 原最小子任务包，包含 Manager 明确引用的审计报告 | **逐字保持相同**，不调用 Selector，不注入图节点 |
| Auditor | 原必需字段、当前执行报告（原有字符上限）+ Manager 引用的审计背景 | 原必需字段、当前执行报告全文 + 所选历史 Execution 片段 |

最新权威审计控制信息包括 status、integrity、contract audit、阻断/缺失/完整性发现和产物处理记录；完成判断继续使用原轮次账本。人工追加指令保留，既进入原角色 Prompt，也参与检索和去重。任务契约、当前状态和固定 Prompt 从未转移进图。

## 6. 配置与运行

复制 `configs/historical_context.toml`，仅将总开关 `enabled = true` 后，通过 CLI 显式加载：

```bash
lh-harness run --task @task.txt \
  --historical-context-config /absolute/path/historical_context.toml \
  --benchmark-name terminal-bench-2.1 \
  --benchmark-task-id actual-benchmark-task-id \
  --run-id actual-run-id
```

这是主包 CLI 的用法，不是修改后的旧 Benchmark 启动脚本。由 Benchmark 集成调用主包时，应传其真实身份：

```python
config = HarnessConfig(
    historical_context=HistoricalContextConfig.load("configs/experiment.toml"),
    benchmark_name=benchmark_name,
    benchmark_task_id=task_id,
    run_id=run_id,
    log_dir=host_log_dir,
)
await manager.run(task=task, env=env, config=config, agent=existing_adapter)
```

生产配置应将 storage.root 设置为**宿主机持久化绝对路径**。默认相对路径以启动目录为基准，不会将图写进远程 Benchmark 容器。CLI 使用实际预留的 Run ID；standalone 的 Task ID 取原始任务摘要。直接 API 调用若没有 Run ID，按真实 log_dir 隔离；调用方重复使用同一 log_dir 表示继续同一存储身份，因此独立实验应显式传新 run_id。非 standalone benchmark 缺少真实 Task ID 时，CLI 拒绝启动图实验；主循环防御性初始化失败则记录警告并使用原流程。

manager.enabled、auditor.enabled 和 retrieval.enabled 独立控制历史替换；maintenance.enabled 只控制提取，原文仍归档。executor.enabled=true 和 executor 非零历史预算会报错。数据库后端、拓宽角色白名单、关闭原文保留或版本保留等不支持的配置会报错，不会静默忽略。

默认 `maintenance_failure=preserve_raw_and_continue`，`retrieval_failure=original_history`。原图缺少任何已知报告、模型超时/输出不合法、来源损坏、索引/存储错误均可回退。`mandatory_only` 必须显式配置。总开关关闭时不创建图，也不增加图调用或历史用量字段。

图处理默认复用 CLI Auditor 的 agent/model/认证及既有超时预算。CLI 构造独立适配器；JSON backend 只修改副本的限制：Codex 使用 read-only sandbox，Claude 副本额外禁用 Bash/MCP；其他后端沿用既有权限机制及无工具指令。它不更改任何任务角色适配器。API 可通过 `historical_context_agent=` 提供使用现有配置构建的独立后端。图处理返回的取消会继续遵循原运行取消边界。

`token_budget=auto` 按原历史实际长度设置独立预算；Auditor 原本没有执行历史，若没有原可选历史则按候选摘要分布设置。若配置模型的真实 `context_window`，进一步扣除完整 Mandatory 和 `output_reserve`。项目原来没有统一上下文窗口目录，因此不会从模型名猜测窗口大小。

## 7. 三轮哈希集成测试

入口：`tests/historical_context/test_integration.py::test_hash_three_rounds_and_mandatory_regression`。

任务是 `SHA256(SHA256(b'abc').digest() + b'def')`，交付 `hash.txt`。角色输出及图模型使用确定性 fixture；Executor **实际计算并写文件**，Auditor 用另一次独立 hashlib 计算和文件读取验收。不是线上 LLM Benchmark。

| 轮次 | 节点 | 内容 |
| --- | --- | --- |
| 1 | E001–E003 | 原伪代码读取、字节拼接转写、失败的链式哈希尝试 |
| 1 | A001–A005 | 图像完整性、转写、SHA256 语义、中间产物不可信、最终计算与交付未解决 |
| 2 | E004–E007 | 修正字节拼接、重算、写最终文件、执行边界与清理 |
| 2 | A006–A010 | 独立重算、转写复查、语义复查、最终文件验证、验收结论 |
| 2 Auditor | E002、E003 | 选择第一轮的相关转写和失败尝试，保留第二轮当前 Executor 全文 |
| 3 Manager | A006、A009、A010 | 只注入第二轮独立重算、最终文件和验收节点，同时保留最新权威门控 |

例子实际建立 `A003 → E002 verifies`、`A006 → E005 verifies`、`A009 → E006 verifies`、`A006 → A005 supersedes`、`A006 → A010 supports`；保留旧版本与证据。节点数量只由测试报告控制，生产代码没有写死节点数量。

回归比较了两次实际角色调用输入：Executor 在仅归一化运行根路径后逐字一致；Manager 和 Auditor 的 Mandatory 部分保持一致；当前 Executor 输出全文存在于 Auditor 输入。另有超过 24,000 字符的当前报告测试。

## 8. 测试与结果

使用已有 Python 3.12.16 环境和 pytest-asyncio；没有新增项目依赖。默认系统 Python 3.9 不符合项目最低要求，且缺少异步插件，因此不作为验收环境。

```bash
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost \
PYTHONPATH="$PWD/src" python -m pytest -q \
  -o asyncio_default_fixture_loop_scope=function tests
```

本机实际解释器为 `/data0/liuxule/anaconda3/envs/evidencepilot/bin/python`。需要可用的本地子进程与回环服务。

新增 33 项测试覆盖：节点/Anchor/多关系、双向索引和限跳扩展、版本、行索引/Hash、提交前后故障恢复、并发单写入者、增量上下文上限、语义别名、无依据摘要拒绝、Executor claimed、独立 Audit 升级、冲突和过期状态、角色权限、四级读取及升级、缺失原文、空结果、去重、预算精简、Mandatory 回归、逐字 Executor 回归、角色开关、显式 mandatory-only、模型失败回退、任务/运行隔离、适配器副本以及真实 usage/估算区分。

主包完整套件最终结果：**538 passed, 2 skipped**。两项跳过分别需要 macOS 的 `/var` 别名和已构建的 Web bundle；均为原有测试。最初两项环境失败已确认原因：本机代理干扰回环 HTTP；相对 PYTHONPATH 在 DeepSeek 测试切换工作目录后无法导入子进程模块。使用 NO_PROXY 和绝对 PYTHONPATH 后通过，没有修改原测试或被测原功能。

Benchmark 附带回归：

- 原 WeaveBench `test_harness_max_steps.py`：**13 passed**。
- 原 `test_runner_argv.py`：**6 failed**，均在导入 DesktopEnv 时缺少 `gymnasium`，尚未进入 runner 断言。
- 没有运行真实 WeaveBench/OSWorld/Terminal-Bench 任务评估，未取得真实模型计费或任务成功率样本；不能用 fixture 的通过率代替 Benchmark 成功率。
- 评分器、Reward 和数据集未改；后续 TB 接入只修改 orchestrator 的可选历史钩子及 Prompt 构建器的可选历史参数。

## 9. Token 统计与成本结论

每个 run 的 `metrics.json` 及最终 `report.json.historical_context` 记录：原可选历史 Token、最终注入历史 Token、各角色输入/输出估算、Graph Maintenance、Retrieval、Raw Retrieval、调用次数和耗时。format repair 和 final response 也计入任务总量。

估算使用 `ceil(UTF-8字节数/3)`，是保守的跨语言近似，**不是具体模型 tokenizer 或账单值**。有 provider usage 时另行累加 input/output/cache usage。缺少任何调用的真实 usage 时，`provider_usage_complete=false`，`provider_total_tokens=null`；已知部分另列，不把估算冒充实际计费。

可重跑哈希 fixture 查看 `HASH_METRICS=...`。保存的完整数字见 `historical_context_hash_metrics.json`。本次示例：

| 项目 | 原来 | 开启图后 | 变化 |
| --- | ---: | ---: | ---: |
| Manager 累计可选历史 | 2,921 | 338 | 减少 2,583，约 88.4% |
| Auditor 累计可选历史 | 973 | 148 | 减少 825，约 84.8% |
| Executor 输入 | 原最小任务包 | 相同 | 逐字回归通过 |
| Graph Maintenance 额外输入+输出 | 0 | 15,919 | 新增 |
| Retrieval 额外输入+输出 | 0 | 6,577 | 新增 |
| 原任务角色输入合计（不含图调用） | 29,496 | 26,292 | 减少 3,204，约 10.9% |
| 全任务输入（含图调用） | 29,496 | 46,056 | 上升 |
| 全任务输入+可见输出 | 36,242 | 55,534 | 上升 19,292，约 53.2% |

这些都是该 mock fixture 的估算，运行目录长度变化可能使绝对值有少量差异。Auditor 的基线 973 Token 是**原来被引用的审计背景**，不是原本不存在的全量历史 Executor 报告。图路径的 Auditor 历史是选中的 E 节点。

因此目前能够确认：Manager/Auditor 历史区和任务角色输入冗余降低，Executor 输入不变；该三轮短任务**总 Token 没有下降**。图维护与检索额外开销必须计入，不能只展示历史压缩率。

## 10. 未解决事项与后续实验

1. 使用相同真实任务、模型、seed/采样设置和运行环境，分别进行关闭/开启图的配对长程 Benchmark；评估成功率、全任务输入输出、缓存命中、费用和耗时，才能回答成功率与真实成本变化。
2. TB 旧版 harness 已通过显式 GraphHistoricalHarborAgent 桥接，21 题入口传入真实 benchmark/task/run 并保留原评分器；OSWorld/WeaveBench 旧版尚未桥接。Web/Supervisor API 暂无新配置字段；当前支持直接 CLI 和 Python 接入，不能假设网页新建或网页 resume 会自动携带本配置。
3. 原文和索引完整性验证可靠，但语义相关性、独立证据含义、遗漏和关系质量仍依赖 LLM；第一版采用摘录式摘要限制幻觉范围，尚未实现自由改写摘要。
4. 当前文件快照/物化和本地词项扫描开销随图增长；LLM 上下文有候选上限，但磁盘存储尚无分片或垃圾回收。不会主动删除历史原始报告。
5. 已有报告未入图时会保持原历史回退；开启维护后不会自动把旧 run 的全部报告重新总结，也不会跨 run 共享图。需要显式增量补录才能从缺失历史中恢复图检索。
6. 待真实长程实验确认收益后，可增加 Query/Selection 缓存、仅处理语义变化、复用已有 Embedding 能力，或通过独立 graph adapter 使用已有配置中的低成本模型；都应将新增调用和状态同步纳入用量与回归验证。


## 真实运行后的修正

2026-12-09 的配对批次出现两组整题超时、图 JSON 封装错误和残留 Skill/Cron 工具调用。具体证据、修复及离线回放见 `historical_context_timeout_analysis.md`。图处理现使用最终 CLI result，TB graph 禁用全部工具/Skills，并采用独立时限和输出上限；原任务角色、任务时限与评分均保留。上述 mock 成本数据不代表这次真实失败批次的成本或成功率。
