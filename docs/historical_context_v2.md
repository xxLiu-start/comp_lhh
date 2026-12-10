# Historical Context Graph V2：实现与验证

V2 是可选的历史经验外挂。三角色工作流、固定基础 Prompt、任务状态和契约维护、任务路由、完成门控以及隐藏评分保持原有职责。历史经历不会成为当前轮独立验证证据。Executor 不检索图，不增加输入字段。

## 开发前审查与调用链

当前仓库同时存在主包和 TB legacy 两套执行入口：

1. 主包：`cli.py` 解析历史配置、构造已有角色 Backend → `manager.run()` 维护状态和契约 → Manager 决策 → 原最小任务包的 Executor → Auditor → 原完成门控。图接在 Manager/Auditor Prompt 组装之前，以及 Executor/Auditor 输出归档之后。
2. 21 题入口：`historical_context.evaluate` 使用准备好的 baseline dataset、离线 Claude 安装、原评分缓存和模型检查 → `GraphHistoricalHarborAgent` → 当前仓库 TB `orchestrator.run()` → `historical_context_bridge` 的可选钩子。
3. 模型：图复用已有适配器、模型和采样设置，使用独立 graph episode 和用量账本。模型只返回 JSON 操作。图导航是应用层 JSON 工具协议，不给任务角色增加工具，也不给图模型开放文件系统工具。
4. 文件存储：不可变 RawArchive、内容 Hash、行引用、文件锁、原子 snapshot 提交点及可重建物化索引继续复用。
5. 计时：原任务仍使用原 Harbor 解析出的预算；本仓库启动器只对启用排除协议的图 Agent 暂停图作用域中的预算计时。

审查发现的问题：两套 Auditor 接入都在图开启时放宽报告长度；旧维护器要求 Summary 是连续原文；一个来源失败会造成角色历史整体回退；旧检索只有 Query/固定限跳召回/一次选择；没有经验链节点、效用审计和缓存有效性协议。

只读清点了开发前可用的 42 份历史图快照，节点总数为 0。旧实验目录部分已清理；保留的 raw 报告可用于重放和烟测，不把旧配置 enabled 或模拟测试当作图检索成功。清点结果在 `historical_context_v2_existing_runs.json`。

## 分阶段修改与保护

| 阶段 | 修改与关键设计 | 验证 | 对原执行行为的影响 |
| --- | --- | --- | --- |
| 0 | 保存 151 项保护清单：固定 Prompt、状态/契约解析、Executor builder、完成门控、原评分辅助代码和任务/测试文件 | Hash 清点与后续逐项比较 | 只读 |
| 1 | 主包和 TB Auditor 恢复原字符上限；加入实际报告字符数与 Prompt Hash；V2 来源按角色/轮次/内容 Hash 管理 | V1/V2 长报告精确回退、角色开关、既有计时测试 | 只修复图版额外输入；关闭图时 Prompt 原样 |
| 2 | 六类节点、语义 Summary、事实证据绑定、新关系、冲突和版本事务 | Schema、缺失引用拒绝、独立验证升级、旧证据版本保留 | 报告归档后的可选图操作 |
| 3 | Planner → JSON 导航工具 → Evidence Reasoner → 重规划/停止 → Selector | 多轮、动态停止、重新规划、工具/深度上限 | 只改变可选历史区 |
| 4 | 主类型为入口，通过有效关系路径授权跨角色节点 | 直接越权拒绝、双向路径、失效节点/边过滤、原始 Hash 验证 | Executor 无变化 |
| 5 | Must/Useful/Optional/Reject；四级读取；最终序列化 Prompt 预算；缓存失效 | Token 上限、LLM 精简、Must 无法容纳时精确回退、缓存重校验 | 不截断 Mandatory Context |
| 6 | 默认关闭的 Utility Auditor；证据引用归因、多次反馈；原隐藏评分返回后补充反馈 | Reward=0 不自动等于 Harmful；保留原 Verifier 对象；效用失败不改评分 | 不修改 Reward，不暴露隐藏评分给任务角色 |
| 7 | 六组消融配置、原始兼容性及保护审计 | 实际结果见本文“验证范围”和 JSON 报告 | 不更改 Benchmark 脚本 |

## 模块结构和文件清单

新增核心代码位于 `src/lh_harness/historical_context/`：

- `experience_construction.py`：LLM 提议经验节点和关系，程序验证后事务提交。
- `evidence_validator.py`：六类逻辑 Schema、事实字段证据绑定、Hash/行号校验。
- `prompts_v2.py`：构建、规划、导航、证据充分性、最终选择、效用审计的独立 Prompt。
- `graph_navigation.py`：七个只读工具及明确的输入/输出 JSON Schema。
- `active_retrieval.py`：多轮控制器、动态停止、最终选择、预算及缓存；不强制用满次数或预算。
- `token_budget.py`：本地模型 tokenizer 与完整序列化 Prompt 预算。
- `utility_auditor.py`：轨迹证据支持的累积效用观察。
- `audit_v2.py`：受保护文件和函数 Hash 审计。
- `smoke_v2.py`：显式的真实模型隔离烟测，使用旧报告和同一 Backend，不执行任务或评分。
- `summarize_v2.py`：对 A–F 使用同一 Provider 用量解析器，离线核对节点组装、角色提交、完成响应和原始评分。

修改的图模块：`schema.py`、`storage.py`、`config.py`、`context_manager.py`、`backend.py`、`metrics.py`、`timing.py`、`evaluate.py`、`harbor_runner.py`。旧 `maintenance.py`、`retrieval.py` 和 `assembly.py` 保留 V1/C 组兼容路径。

接入修改：主包 `manager.py`；TB 的 `historical_context_bridge.py`、`historical_context_harbor_agent.py`、`orchestrator.py`。角色固定 Prompt 目录未修改；基础 Prompt 常量和 Executor builder 由保护清单校验。

其他交付：`configs/historical_context.toml`、`configs/historical_context_v2/*.toml`、`evaluation/run_historical_context_v2_ablations.sh`、可选 tokenizer 依赖、`tests/historical_context/test_v2.py`、既有 Backend/集成/TB 测试的回归扩充，以及本中文文档、工具 Schema/Prompt 导出和保护审计 JSON。

## 数据结构与证据

保留统一的 `ContextNode` 外壳，V2 使用 `metadata.schema_version=2`：

```text
node_id: A/E/P/R/V/T + 唯一序号
node_type: audit_context / execution_context / problem_context /
           repair_context / verification_context / semantic_anchor
source: role, round_id, report_id
content: title, summary, search_description,
         details: experience, operational_insight, fact_bindings, independent_evidence
metadata: reliability, validity, applicable_roles, created_at, updated_at,
          modification_reason, reliability_history, optional utility observations
raw_refs: raw_file, fragment_file, start_line, end_line, content_hash, raw_hash
version, anchors, token_estimate
```

六类逻辑字段定义在 `EXPERIENCE_FIELDS`。不要求一份报告包含所有节点类型。Anchor 的主题、别名、任务分类保存在内容中；关联节点通过 `about` 和 `semantic_index.associated_node_ids` 导出。LLM 决定节点类型、语义分组、修复经验和关系；程序只按这些显式操作分配 ID、绑定证据、检查端点和方向。

每个非空事实字段必须有 `fact_bindings`。例如 `experience.outcome` 与 `summary` 都要指向证据列表里的行引用。Summary 可以改写语义，不再要求逐字摘录；L2 会同时提供结构化经验和原始片段，L3 校验整份原文件及片段 Hash 后读取。没有原文就返回 unavailable/失败，不能由 Summary 生成原文。

机械验证证明的是可追溯性，不等于机器证明语义蕴含。LLM 仍可能误解证据；Executor 来源默认不能成为独立 verified。只有有独立原文证据的可信 Auditor/Verification，加上显式验证关系，才允许升级执行事实。

关系沿用 `source,target,relation` 的有向存储字段，并增加 `confidence,validity`。支持 14 种关系。`diagnosed_by` 必须 Execution→Audit，`identifies` 必须 Audit→Problem，`repaired_by` 必须 Problem→Repair，`validated_by` 必须 Execution/Problem/Repair→Verification。相似性不会由程序自动转为因果关系。

新结论通过新节点及 `supersedes`/`contradicts` 保留原文；旧节点的可靠性/有效性变化保存新版本和修改原因。执行自述不能单方面把 verified 历史标为已取代。效用反馈也不删除节点或改变事实可信状态。

同一 source/target/relation 的冲突重复写入会被拒绝，不静默覆盖关系的证据或置信度。当前通过新增有证据的审计节点和显式纠正关系表达关系结论变化；尚未实现原地边版本编辑。原始文件按原字节保存和校验，包括 CRLF 换行。

## 部分失败与重试

V2 canonical snapshot 记录 `sources`：按 `role:round_id:report_hash` 保存 processed/unavailable、尝试次数、错误、源文件和审计可信状态。成功处理某轮，不代表其他轮也成功；一次失败不会熔断该角色后续所有轮次。

选择前仅重试缺失来源，达到 `max_source_retries` 后保留 unavailable。成功轮次继续可以检索；如完全没有可用主入口且存在缺失来源，返回原历史 Prompt。每个检索 session 记录 graph_version/source_rounds/processed_rounds/missing_rounds/failed_sources。任何异常都不会把缺失轮次伪装为已处理。

V1 作为 Existing Graph 消融保留旧完整性回退策略；V2 的部分可用策略用于 C/D/E/F。

## LLM 主动检索协议

1. Planner 根据当前角色、任务、状态、契约及最新审计门控决定需求，允许直接 stop。
2. Navigator 输出 `tool_calls:[{name,arguments}]`；控制器验证参数并执行只读工具。
3. Evidence Reasoner 返回 sufficient/insufficient/unavailable、支持点、缺口、矛盾与下一步建议。
4. insufficient 时，LLM 可以输出 revised_plan、换检索方向、查邻居、读原文；其余状态停止探索。
5. 最终 Selector 对已实际观察的节点给出 Must/Useful/Optional/Reject、读取级别、相关性/证据/适用性理由和原有可靠性。允许空集合。

工具：`inspect_graph_overview`、`find_nodes_by_concept`、`inspect_node`、`inspect_neighbors`、`traverse_relation`、`read_node_details`、`read_raw_evidence`。完整工具协议导出到 `historical_context_v2_navigation_tools.json`，Prompt 导出到 `historical_context_v2_prompts.json`。

默认最多 5 轮、12 次工具调用、路径深度 3，总检索作用域 30 秒；这是上限，不是固定遍历计划。关键词仅响应 LLM 的 concept 请求，用于排序候选；最终注入由 LLM 选择。每次选择和所有工具结果写入 `retrieval_traces/`，可以核对是否真正发生主动检索。

实际 Qwen/Claude CLI 还可能将图工具提议输出为原生 `tool_use`。图 Backend 只在 CLI 初始化明确 `tools=[]`、工具名属于上述七项且终止状态合法时，将其转换为数据提议；仍由同一权限校验器执行。不会给 CLI 开放原生工具。真实流 fixture 覆盖了此情况，以及旧适配器把成功单轮误标为 steps_capped 的边界。空的已授权历史入口直接返回空历史，不为零节点图支付规划调用。

Manager 的主入口是 Audit，Auditor 的主入口是 Execution。跨角色节点只能从已授权节点沿有效证据边解锁；直接猜一个 Repair ID 或 raw 路径会被拒绝。工具参数不接受 Task/Run 路径；只操作当前 FileStore。失效/被取代节点、无效边和当前轮节点不会作为历史经验读取。检索时可双向查询，但记录的边方向始终保留。

## 预算、Prompt 公平性和缓存

Auditor 当前报告在图开启/关闭/失败时都使用原 `verifier_task_output_chars` 或 `auditor_output_chars` 的 `_clip_preserve` 策略。截断标记也计入实际字符数；完整报告仍在归档中，不能因为历史图开关改变当前报告长度。完整报告实验如需进行，应另设两个组都一致的原配置字符上限。

Manager/Auditor 的最终 Prompt Hash 和 Auditor 实际收到的报告字符数写入原事件日志；图接入另记录原 Prompt Hash、最终 Hash、是否逐字相同。失败回退返回原构建器原字符串，不保留图门控或其他额外改动。

```text
history allowance = actual serving window − serialized mandatory prompt
                    − output reserve − explicit safety margin
```

V2 严格配置使用实际模型的本地 `tokenizer.json`，对完整历史包装和最终角色 Prompt 重新编码检查。预算不足时先请求 LLM 精简，再将非 Must 降至 Summary，再移除 Optional、Useful；Must 仍无法容纳时显式失败并精确回退原 Prompt，绝不切掉 Mandatory。

上下文窗口不从模型名称推断。真实评估使用原 endpoint check 验证得到的 `context_length`；也可显式指定 `--history-context-window`。tokenizer 从实际配置的本地模型目录发现或用 `--history-tokenizer` 指定。严格模式缺少窗口/tokenizer 就回退并记录原因；非严格 API 配置使用明确标记的 UTF-8 上界估算，不冒充真实 Token。窗口未知时 auto 预算按已观察历史/候选摘要分布限制。

精确计数范围是交给角色 Backend 的最终文本 Prompt；Claude CLI 内部系统和工具定义不由该外挂重新生成。应在 safety_margin 中为这部分提供足够余量，尤其是小上下文模型。Provider 的真实账单 usage 单独记录，包含原适配器能报告的内部开销和多次调用。

缓存默认关闭。Key 包括 graph revision、角色/轮次、完整 Mandatory Hash、检索目标/最新审计 Hash、配置。缓存保留 plan、路径、证据访问和选择，不把 Mandatory 存为节点。命中后重新验证节点、边和原始 Hash、读取内容与当前预算。新增节点、状态/目标/审计变化、有效性或效用版本变化均使缓存失效。

缓存命中不会重复计入原 session 的模型轮数和工具次数。每次检索分配独立 session_id；单个缓存证据损坏会失效并重新检索，其他有效历史仍可使用。

## Utility Auditor

默认关闭。打开后，在后续审计记录可用时读取实际注入 ID、实际 Prompt、Manager/Executor 输出、工具轨迹、后续审计及原节点证据。真实隐藏 Reward 返回后可补充一次独立观察；隐藏 Reward 不会进入后续任务角色 Prompt。

每项 Helpful/Harmful/Redundant/Unused 判断有理由、置信度和轨迹行引用。Helpful/Harmful/Redundant 需要可读的原句证据；Unused 可说明未观察到使用，不能伪造使用证据。Reward=0 与类别之间不存在固定映射。记录多次观察及计数、风险标记、检索先验，单次结果不会永久冻结或删除节点。

`utility/*.json` 保存归因证据与源 Hash；版本化节点只增加效用元数据，保持事实可靠性/有效性。反馈可影响底层候选排序先验，但最终选择仍由 LLM 决定。Utility 失败保留原执行和原 Verifier 返回结果。

完整 Prompt 引用、归因原句和隐藏 Reward 仅存放在私有 utility 账本；可检索节点只保存分类、置信度和事件引用，避免把当前 Mandatory 内容和隐藏 Reward 带回图。组装 Prompt 本身不触发效用审计，必须先有对应角色 Backend 的实际提交记录。

## 时间与成本

```text
Agent Execution = 实际墙钟 − Graph Processing
End-to-End = Agent Execution + Graph Processing
```

Graph Processing 包括归档/构建/维护、主动规划/导航/证据读取/选择和效用审计。只有图作用域暂停预算；原三角色预算、工具执行、调度和门控不变。每个 Trial 有独立时钟，取消传播与子进程清理继续生效。

隐藏评分后的 Utility 补充时间增加真实端到端/图开销，不增加 Agent 执行时间。原 Harbor `agent_execution` 时间戳仍保留真实墙钟；`graph_time.json` 提供调整后的时间及 post_verifier_utility_seconds。

`metrics.json` 分开保存估计 Token、已知 Provider usage、未知 usage 调用。取消和超时也记录未知用量；总量不完整时真实 total_tokens 为 null，不把缺失值当成 0。研究指标包含构建接受/拒绝、关系、充分性/路径/读取/选择/实际注入、部分覆盖、预算利用率与效用反馈。Useful/Redundant Token 在效用判断前为 null，避免假定所有被选节点都有效。

CLI 返回 modelUsage 时统计包括其后台调用的聚合费用，优先于仅包含主响应的 usage。离线比较必须用 `summarize_v2` 对六组统一重算，保留原评分/超时不变：

```bash
PYTHONPATH="$PWD/src" conda run -n terminal-bench-2-1 python \
  -m lh_harness.historical_context.summarize_v2 /absolute/job/path \
  --output /absolute/new-summary.json
```

区分 selected/assembled IDs、实际提交给角色 Backend 的 IDs，以及观察到 Provider 完成响应的 IDs；缺失来源、仅组装 Prompt 或仅 enabled 的运行不能标为完整实现成功。

## 存储目录

```text
runtime/historical_context/{benchmark}/{task}/{run}/
  graph/{snapshot.json,manifest.json,nodes/,anchors/,versions/,edges.jsonl,
         graph_history.jsonl,incoming_index.json,outgoing_index.json,semantic_index.json}
  raw/round_001/{manager_output.md,executor_output.md,auditor_report.md,*_tool_trace.jsonl}
  fragments/{id}.{content_hash}.md
  retrieval_traces/{role}_{round}_{hash}.json
  retrieval_cache/{hash}.json
  utility/{event_hash}.json
  metrics.json
```

Raw 先于 LLM 保存且不可覆盖。节点和关系在锁内完成验证，以原子 snapshot 替换为提交点；物化中断可重建索引。缺失/损坏证据只产生 unavailable，不靠摘要填补证据。

## 配置与运行

`configs/historical_context.toml` 的总开关仍是 false，version=v2。旧文件省略 version 时按 v1 兼容；配置缺失不会默认打开图。construction、maintenance、active_retrieval、retrieval、roles、utility、cache 有独立开关。V2 关闭 active_retrieval 时使用原历史 Prompt；C 组显式选择 legacy strategy，区别于关闭检索。

单跑 V2（按实际环境调整模型 URL）：

```bash
bash evaluation/run_historical_context_21.sh --historical-context on \
  --task-concurrency 3 --base-url http://172.17.0.1:8010/v1 \
  --history-config configs/historical_context_v2/E_v2_cross_role.toml \
  --graph-time-accounting exclude
```

如果旧终端未继承已经授予的 Docker 组，可以用 `sg docker -c '上述完整命令'` 启动；只读预检加 `--print-config`。

六组顺序消融：

```bash
bash evaluation/run_historical_context_v2_ablations.sh --task-concurrency 3 \
  --base-url http://172.17.0.1:8010/v1 --graph-time-accounting exclude
```

真实宿主机烟测中，一次 CLI 调用的启动及模型开销超过了 30 秒。默认上限不保证在该环境能完成主动检索；先跑单题并检查 fallback。可显式调整独立图预算，所有组统一转发并记录配置，原三角色预算保持不变：

```bash
bash evaluation/run_historical_context_v2_ablations.sh --task-concurrency 3 \
  --base-url http://172.17.0.1:8010/v1 --graph-time-accounting exclude \
  --history-maintenance-timeout 180 --history-retrieval-timeout 900
```

180/900 是本次隔离诊断采用的宽松上限，不是性能测量结论或推荐最优值。图时间排除不消除这些实际墙钟和 GPU 成本。`--print-config` 仅检查配置/缓存，不探测模型推理延迟。

| 组 | 构建 | 检索 | 跨角色 | 预算 | Utility |
| --- | --- | --- | --- | --- | --- |
| A Original | 关闭 | 原历史 | 关闭 | 原始 | 关闭 |
| B Existing | V1 | V1 | 关闭 | V1 auto | 关闭 |
| C Construction | V2 | legacy | 关闭 | legacy auto | 关闭 |
| D Active | V2 | 主动 | 关闭 | 历史固定 12000，受实际窗口限制 | 关闭 |
| E Cross-role | V2 | 主动 | 开启 | 同 D | 关闭 |
| F Full | V2 | 主动 | 开启 | 动态窗口/历史分布 | 开启 |

D/E 的数值是显式的消融实验参数，生产默认不硬编码该历史预算。六组共用同一原模型配置、采样、任务清单、并发和原 Agent 预算；分别创建 Run 与输出目录。Manifest 保存实际历史配置、时间协议与原 endpoint 检查结果。观察到模型 ID 相同不足以证明权重未被外部替换，严格实验还应保存模型权重和服务启动快照。

脚本遇到基础设施错误停止。enabled 不代表 realized：正式汇报必须检查 nodes_created、有效关系、active session、工具调用、injected_node_ids 和 fallback，区分完整图、部分图和回退。旧结果不会被追溯改写。

## 验证范围与未完成的实验结论

最终完整回归：**617 passed，2 skipped，31.88 秒**。跳过项分别依赖 macOS `/var` 别名和未构建的 Web bundle。历史图专项回归另有 **111 passed**。151 项保护 Hash 全部未变；Original 与 Full V2 的真实 Harbor `--print-config`（21 题、并发 3、原缓存）均退出码 0。详细机器记录见 `historical_context_v2_validation.json`。`tests/historical_context/fixtures` 保留真实旧 Executor 和 V2 原生图工具提议流、来源 Hash；结构化 JSON 解析的变换对照明确标为合成控制。既有真实 CLI+本机假 API 测试继续覆盖工具为空、重复 JSON、非 JSON、超时和取消。

模拟测试验证了真实角色调用链里的节点注入、Prompt/预算等价性、哈希文件写入和独立重算。它不能证明真实模型会遵守所有协议，也不能证明成功率、效用因果归因或 Token 净收益。六组完整真实 Benchmark 还需要单独运行；在此之前不宣称 V2 提高性能。

### 哈希任务可复现测试

`test_integration.py::test_hash_three_rounds_and_mandatory_regression` 保留原验收示例：Round 1 创建 E001–E003/A001–A005，Round 2 创建 E004–E007/A006–A010，Round 3 Manager 只注入 A006/A009/A010；Round 2 Auditor 读取 Round 1 的 E002/E003，当前 Executor 报告保留原截断策略，Executor Prompt 在仅归一化两次测试各自临时目录后逐字相等，任务字段不归一化。这是 Mock LLM 驱动的真实调度集成测试，节点数量只由测试报告确定。

V2 的 `test_v2.py` 进一步验证经验链：Round 1 E001→diagnosed_by→A001→identifies→P001；Round 2 P001→repaired_by→R001→validated_by→V001，A002 验证 E002。Round 3 Manager 经 4 轮主动导航、读取修复原文后选择 A002/R001/V001。Auditor 测试从执行入口通过 verifies 入边获取审计证据。`test_v2_actual_three_role_loop_injects_nodes_and_keeps_executor_bytes` 把主动检索接入实际三角色调用循环，并逐字比较 Executor 输入和三个角色预算。

真实模型隔离重放使用同一 Qwen3.8-27B 服务和旧 code-from-image 原始报告，保留完整 Raw，但为了诊断显式只向构建模型展示指定行，并记录 partial。烟测 05 生成 A001 和三个 Anchor；烟测 06 生成 E001。实际节点、关系、行引用、Hash 和对应原文见 `historical_context_v2_example_node.json`。

烟测 10 显式续接同任务隔离图，Manager 经 2 轮、4 次工具调用判断 sufficient，选中 A001，已生成的 Manager Prompt 包含 386 个历史 Token；该次检索 Provider usage 为 23650 Token。烟测 11 的 Auditor 经 3 轮、8 次工具调用和 Details 读取，发现缺失独立审计链后判断 unavailable、停止探索，仍选择 E001 作为 claimed 执行背景，已生成的 Auditor Prompt 包含 382 个历史 Token；该次检索 Provider usage 为 39383 Token。两次最终 session 无检索异常或原 Prompt 回退；缺失来源仍保留 partial/unavailable，不标记完整图成功。

以上两次检索合计 63033 Provider Token，只是隔离检索开销，不包括构建、任务角色推理，也不是压缩收益或总任务成本。早期协议/网络/超时诊断失败记录均保留在烟测目录和相应 metrics 中；存在未知 usage 时不计算完整累计真实成本。

部分重放来源、显式放宽的图超时及既往失败均保留，不能把该烟测标为完整 Benchmark 图成功。真实跨角色经验链效果、Utility 因果归因和六组任务成功率仍需正式评估。

### 当前可以回答的指标

Executor 输入和原角色预算：回归逐字/逐字段相同。Manager/Auditor 实际历史 Token 减少量、整个任务总 Token 是否下降、Benchmark 成功率是否变化：尚无 V2 配对真实 Benchmark 数据，不能给出数值或提升结论。图额外 Provider 用量已单独记录；烟测及模拟测试不能替代 A–F 消融结果。
