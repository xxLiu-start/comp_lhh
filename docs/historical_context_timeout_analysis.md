# 21 题配对评估全超时：实际诊断

分析目录：`output/historical-context-comparison-21/comparison-20261209-025857-582104`。

## 结论与适用范围

original 和 graph 两批各 21 题，均记录整题级 `AgentTimeoutError`。直接终止原因是 Harbor 的题目 Agent 执行总时限，包住整个 Manager→Executor→Auditor 多轮循环；不是把 `max_rounds=25` 跑满，也不是网络白名单 UserWarning。

两批继承相同的原题时限，没有配置 `agent.override_timeout_sec`：

| 整题时限 | 题数 |
| --- | ---: |
| 900 秒 | 11 |
| 1200 秒 | 3 |
| 1800 秒 | 5 |
| 3600 秒 | 2 |

内部配置的 Manager/Auditor 单次 600 秒、Executor 单次 1800 秒、最多 25 轮，并不会延长上述整题时限。实测七题并发下，已结束的 episode 时长中位数如下；包括 CLI、工具和模型时间，不应当作纯 GPU 解码时延：

| 角色 | original | graph |
| --- | ---: | ---: |
| Manager | 179.2 秒 | 174.3 秒 |
| Executor | 222.7 秒 | 231.4 秒 |
| Auditor | 357.2 秒 | 560.3 秒 |
| 图处理 | — | 227.3 秒 |

这是实际并发配置下的耗时证据；降低并发是否足够，需要新单题测试，不能由这组数据直接推定。

## 具体时间线

原始版 `kv-store-grpc__Zfg9Dt3`：Manager 约 200 秒，Executor 约 221 秒，Auditor 约 341 秒；第 770 秒才进入第二轮 Manager，第 900 秒被 Harbor 取消。

图版 `kv-store-grpc__sQE6i96`：Manager 约 117 秒，Executor 约 193 秒，图维护约 192 秒；第 509 秒才开始 Auditor，第 900 秒被取消。图维护同步消耗同一个整题预算。

原始版 `code-from-image__K7gX582` 的隐藏评分是 1，但 Harness 正在第二轮审计时触及 1200 秒；`portfolio-optimization__puXZKuK` 评分也为 1，仍在循环中触及 3600 秒。因此 Agent 超时不能直接等同于产物完全错误。保留原始 reward 和异常状态，不改写它们。

## 历史图接入的真实缺陷

21 个 graph run 没有成功写入图节点。共启动 22 次图处理 episode，14 次返回并记录维护失败，另外 8 次在返回前被整题时限中断：

- 5 次模型/角色调用 timeout，1 次 error。
- 8 次 JSON 解码失败，其中 4 次 Extra data；另 4 次非 JSON 起始内容。
- 另有 5 次检索完整性检查失败并回退原历史。
- 实际成功的图节点注入为零。本批不能用于判断正常工作的图检索是否有收益。

CLI metadata 将 assistant 文本与 final result 拼在一起；相同 JSON 出现两遍时，旧 JSONBackend 直接解析这个拼接结果，导致 Extra data。应从 provider stream 读取最终 result。

Graph 角色的 deny-list 未覆盖当前 CLI 暴露的 Skill、AskUserQuestion、Cron、Workflow 等工具。真实日志中发生了 `Skill(claude-api)`、`Skill(deep-research)`、AskUserQuestion 和 CronList 调用，部分返回变成工作流说明而不是 Graph Operations。这是图接入问题，不能归因于用户任务。

图处理还沿用了 600 秒、200 turns、65536 output tokens 的普通角色预算；一次维护最长耗时约 661 秒，失败前已占用大量整题时间。

## 已实施的修复

1. 图 JSON 读取优先采用 CLI 最终 provider result，保留严格 JSON/Schema/原文依据校验。
2. TB graph 角色使用 `--tools '' --disable-slash-commands`；配置了 API key 时增加 `--bare`，不加载 hooks、插件和 CLAUDE.md。Manager/Executor/Auditor 的原命令保持不变。
3. 图调用使用独立预算：维护默认 60 秒、检索默认 30 秒，最多一轮响应。TB graph 输出上限默认 4096 tokens；原三角色仍保持原模型、采样与输出设置。取消时依然等待原进程清理，清理耗时可能延长实际返回时间。
4. 超时或不合法输出继续归档并回退；某来源提取失败后，本进程不再为后续同来源报告重复支付无法形成完整历史的提取调用，另一来源不受影响。原文始终归档。
5. 未延长原题时限，未修改评分脚本、Reward、数据集、已完成的输出目录或真实历史图。

新配置位于 `configs/historical_context.toml` 的 maintenance/retrieval.timeout_seconds 和 maintenance.max_output_tokens。超时的调用缺失真实 usage 时记为 unknown，不冒充零成本。

## 验证

使用此次保存的真实 stream 进行离线回放，没有再次调用模型，也没有把回放节点写入旧 run：

- 4 个最终 JSON 可以正确解码。
- 其中 1 份非空操作通过全部原文依据校验，在临时图中产生 5 个 Execution 节点；另一份合法空集合通过。
- 2 份摘要不在对应原文范围内，继续拒绝，不为通过测试放松事实校验。
- 5 份最终非 JSON 响应继续拒绝；工具/工作流错误输出不应被强行当作证据。

回放细节见 `historical_context_real_cli_replay.json`。

新增了重复 JSON、最终响应优先级、独立时限、取消/回退、失败后停止重复维护的回归。还使用缓存的真实 Claude CLI 对接本地伪造 Messages API，确认初始化工具列表及请求 tools 均为空，JSON 解析成功；该测试没有调用实际模型、GPU 或 Benchmark。

后续应先用 N=1–2 做单题真实模型验收，确认完整角色闭环、非空图节点及后续检索注入，再决定是否重跑 21 题。此次没有自动重跑。扩大整题时限属于另一种实验协议，需要显式选择，不能悄悄修改本次原题预算。
