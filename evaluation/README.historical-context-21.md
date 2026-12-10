# 开启历史图评估既有 21 道题

当前默认图配置已升级为 V2（全局默认仍关闭，评估入口通过 on 显式开启）。V2 的六组消融、证据约束、主动工具检索、真实验证范围和限制见 [中文技术文档](../docs/historical_context_v2.md)。默认 30 秒图检索上限在本机宿主 CLI 烟测中可能不足；可用独立的 `--history-retrieval-timeout 900 --history-maintenance-timeout 180` 做诊断，不改变任务角色预算。这些数值是诊断上限，正式实验应统一配置并保存 fallback 记录。

在当前仓库执行：

```bash
cd /data0/liuxule/project/LHH/llh/LongHorizon-Harness
N=5
bash evaluation/run_historical_context_21.sh \
  --task-concurrency "$N" \
  --base-url http://172.17.0.1:8010/v1
```

`N` 是最多同时运行的题数。完成一道后 Harbor 自动补入下一道，直到 21 道题全部结束。默认 `N=1`，每题一次，沿用既有 baseline 的重试与角色超时配置。**图版默认将图维护和检索时间排除在整题超时预算之外**，原始版仍按原墙钟计时；需要原墙钟协议时传 `--graph-time-accounting wall`。本入口默认开启历史图，Manager/Auditor 默认开启检索，Executor 输入机制不变；传 `--historical-context off` 可运行原始循环，不创建图或进行图调用。不会改变全局默认配置。

这份清单来自之前实际使用的 `evaluation/skill-evolution-training-21.txt`，已复制到本仓库 `evaluation/historical_context_21_tasks.txt`。实际数据是 **a-evolve Terminal-Bench 2.0 / Inspect → Harbor 适配集**；“21”表示题数，不表示 TB2.1 数据集版本。

当前机器默认复用 `/data0/liuxule/project/LHH/LongHorizon-Harness` 内已经准备好的数据、Qwen3.8-27B 模型配置、离线 Claude Code 2.1.176、评分依赖缓存与模型通信辅助代码。运行的角色 Prompt 和调度循环来自**当前仓库** `eval/TB-harness/Harness/src`，图模块来自当前仓库 `src/lh_harness/historical_context`；不修改旁边的旧仓库。

只预览计划，不检查 Docker、不调用模型：

```bash
bash evaluation/run_historical_context_21.sh --task-concurrency 5 --dry-run
```

检查既有镜像/离线评分缓存并让 Harbor 解析最终配置，不启动题目容器或推理：

```bash
bash evaluation/run_historical_context_21.sh --task-concurrency 5 --print-config
```

实际评估沿用原入口的模型接口、工具调用、图片能力和 Docker 连通性检查，以及运行中的模型服务监测。模型服务需要已经启动；不会自动加载另一份模型。Base URL 必须可从题目 Docker 容器访问，`127.0.0.1` 指向容器自己。示例沿用原实验的 `172.17.0.1:8010`；Docker 网关不同则传真实地址。

可选参数：

| 参数 | 用途 |
| --- | --- |
| `--task-concurrency N` | 并发题数，正整数 |
| `--task-file PATH` | 题目清单；一行一个 ID，不允许重复或路径 |
| `--baseline-root PATH` | 已准备 baseline runtime 的仓库位置 |
| `--tasks-dir PATH` | 已适配且准备好评分缓存的数据集目录 |
| `--config PATH` | 原 baseline YAML；保留模型、采样、任务/评分超时 |
| `--historical-context on/off` | 显式开启/关闭图，默认 on |
| `--graph-time-accounting exclude/wall` | 默认 exclude：图维护和检索不消耗整题超时预算；wall 恢复原墙钟预算；关闭图时始终使用原计时 |
| `--history-config PATH` | 历史图参数；总开关由 on/off 决定 |
| `--history-root PATH` | 宿主机图持久化根目录 |
| `--history-retrieval-timeout SECONDS` | 覆盖图主动检索 session 与 Backend 时限，不改变原角色预算 |
| `--history-maintenance-timeout SECONDS` | 覆盖图构建 Backend 时限，不改变原角色预算 |
| `--history-tokenizer PATH`、`--history-context-window N` | 实际模型 tokenizer.json 和实际服务上下文窗口；默认从原模型/已验证 endpoint 获取 |
| `--jobs-dir PATH`、`--job-name NAME` | 结果位置与批次名 |
| `--auth-scheme none/bearer/x-api-key` | 沿用原入口认证方式，默认 none |
| `--api-key-env NAME` | 使用指定环境变量的凭据，不把 Key 写进命令 |
| `--offline-claude-binary PATH` | 已缓存的同版本 Claude 可执行文件 |
| `--verifier-runtime PATH` | 已准备的原评分依赖缓存 |

默认日志与评分结果：

```text
output/historical-context-21/{job-name}/
```

每题独立历史图：

```text
runtime/historical_context/terminal-bench-2.0-inspect/{真实TaskID}/{Harbor context_id或trial_name}/
```

Task ID 从 Harbor trial 的 `config.json.task.path` 获取，Run ID 使用 Harbor 分配的真实 context_id 或 trial_name；无法取得时拒绝共享图。图调用使用单独的角色实例、episode 目录和用量账本，仍复用原 Verifier 模型/代理/采样配置，禁止图角色使用工具。图维护与检索 Token 会加入 Harbor 的任务总用量，同时单独写入历史图 metrics；最终完成判断和隐藏评分仍调用原函数和脚本。

验证范围：已完成三轮 legacy-loop 的图开关回归、Executor Prompt 逐字对比、跨轮节点注入、最新门控保留、原文保存、N 参数和 21 题清单检查；已实际运行 `--print-config` 核对 Harbor 最终配置。首次真实 21 题运行及失败诊断见本文末尾。新的计时协议已用模拟模型和实际安装的 Harbor 验证，尚未重跑真实模型的 21 题评估。运行后应检查各题 metrics 的维护/检索失败及回退记录，不能只根据配置为 enabled 就认定图检索成功。

## 原始 LHH 与历史图版顺序对比

复用现有模型服务，先跑关闭历史图的原始三角色循环，再跑开启历史图的同一批 21 题：

```bash
cd /data0/liuxule/project/LHH/llh/LongHorizon-Harness
N=5
bash evaluation/run_historical_context_comparison_21.sh \
  --task-concurrency "$N" \
  --base-url http://172.17.0.1:8010/v1
```

2026-12-09 本机检查确认，8010 服务实际使用 GPU `4,5,6,7`，模型 ID 为 `/data0/liuxule/project/models/Qwen3.8-27B`；此命令复用该服务，不重启或重新加载模型。评估程序通过 HTTP 访问模型，给评估客户端设置 `CUDA_VISIBLE_DEVICES` 不会改变已启动服务使用的显卡。

两批串行运行，每批最多并发 N 题；关闭模式不创建图、不增加图调用。模型、采样参数、题目清单、重试和评分机制相同。第一批因执行或基础设施错误非零退出时，脚本停止；正常完成但题目得分为 0 不等同于脚本运行错误。

默认的新计时协议对图版排除图处理开销；要显式指定该协议，命令末尾添加 `--graph-time-accounting exclude`。两批都按原始墙钟时限比较时，添加 `--graph-time-accounting wall`。

输出分开保存：

```text
output/historical-context-comparison-21/{批次ID}/original/{job-name}/
output/historical-context-comparison-21/{批次ID}/graph/{job-name}/
```

可用 `LHH_COMPARISON_OUTPUT=/absolute/path` 指定配对结果目录，`LHH_COMPARISON_RUN_ID=自定义批次ID` 指定批次。连续脚本负责设置两批各自的 jobs-dir 和 job-name；其他参数转发给两批。末尾添加 `--dry-run` 可预览两个启动计划，添加 `--print-config` 可检查两份 Harbor 配置而不启动推理。

单独运行某个模式也可以：

```bash
bash evaluation/run_historical_context_21.sh --historical-context off --task-concurrency 5 --base-url http://172.17.0.1:8010/v1
bash evaluation/run_historical_context_21.sh --historical-context on  --task-concurrency 5 --base-url http://172.17.0.1:8010/v1
```


## 首次真实运行的超时诊断

批次 `comparison-20261209-025857-582104` 两组均触及原题整题时限，图维护还存在 CLI 重复 JSON 与残留工具调用问题。已修复图接入，并增加维护 60 秒、检索 30 秒的独立时限、单次响应及图角色 4096 输出上限；不修改原题时限或评分。完整依据及回放结果见 `docs/historical_context_timeout_analysis.md`。后续先用 N=1–2 单题验收，不应直接重复此批全量对比。

## 图开销不计入任务时间

按用户要求，默认 `--graph-time-accounting exclude` 使用：

```text
计入任务预算的时间 = Agent 实际墙钟时间 − 图维护时间 − 历史检索/节点选择时间
```

排除范围包括报告归档、LLM 语义提取/摘要/关系维护、图校验写入，以及 Query 生成、图召回、LLM 节点选择、精简重选和读取粒度解析；失败和清理耗时也在对应范围中。三角色调用、工具执行、当前轮审计及其他调度时间照常计入预算。图 LLM 自身的维护 60 秒、检索每次调用 30 秒上限仍有效。图 Token 仍完整计入费用/用量统计。

入口在本仓库的 `historical_context.harbor_runner` 中安装仅针对启用该协议的图 Agent 的超时适配：暂停图作用域中的预算计时，恢复后继续剩余预算。原始 Agent、角色预算、Benchmark 文件、评分函数和已安装 Harbor 源文件保持原样；不放大静态 timeout multiplier，不吞掉外部取消。

每题 Agent 日志目录新增 `graph_time.json`，正常结束、超时和取消时均尝试写出：

| 字段 | 含义 |
| --- | --- |
| `wall_elapsed_seconds` | 实际墙钟耗时 |
| `graph_overhead_seconds` | 图处理总耗时，嵌套作用域不重复累加 |
| `graph_overhead_by_kind` | maintenance/retrieval 分项耗时 |
| `task_elapsed_seconds` | 墙钟减去图处理后的耗时 |
| `budget_elapsed_seconds` | 当前协议实际计入预算的耗时 |
| `task_timeout_seconds` | Harbor 从真实任务配置解析出的原时限 |
| `time_accounting` | exclude_graph 或 wall |

正常结束的 Harness `report.json` 同时保存墙钟、图开销和任务时间；exclude 模式的 `elapsed_seconds` 使用扣除后的任务时间。Harbor 的 `agent_execution` 起止时间保留真实墙钟，调整后的时间见 `agent_result.metadata.graph_time`。批次 manifest 记录 `time_accounting` 与 `standard_wall_clock_timeout`。

这是**排除图开销的实验计时协议**，可能获得超过原墙钟时限的实际运行时间，应与原墙钟协议的结果明确区分。旧批次结果不做追溯改写。排除计时不会消除图推理在共享模型服务中占用的计算资源，也不会缩短用户实际等待时间。

2026-12-09 验证：完整测试 `565 passed, 2 skipped`；跳过项是 macOS `/var` 别名与未构建的 Web bundle。计时测试覆盖维护/检索暂停、角色预算耗尽、维护失败后恢复、嵌套去重、取消传播、并发隔离、开关与启动器。使用实际 Harbor `_run_agent_phase` 和图 Agent、模拟模型/环境验证扣除与墙钟两种协议，校验已安装 Harbor 源码 Hash 未变；三轮哈希集成回归验证跨轮节点选择与 Executor 输入一致。该验证不调用真实模型或运行真实 Benchmark 容器。

## Docker 镜像预检失败

`Evaluation not started: Command '['docker', 'image', 'inspect', ...]' returned non-zero exit status 1` 表示在启动 Harbor 前的原评分环境预检失败。顺序对比脚本此时停止，尚未开始原始版题目，也不会进入图版。之前启动器只显示异常命令，丢失了评分缓存检查捕获的 Docker stderr；现已补充原始 stderr，保留预检和退出码，不跳过镜像/评分缓存校验。

在启动评估的同一个 shell 检查：

```bash
docker info
docker context show
docker image inspect alexgshaw/caffe-cifar-10:20251031 --format '{{.Id}}'
bash evaluation/run_historical_context_comparison_21.sh \
  --task-concurrency 3 --base-url http://172.17.0.1:8010/v1 --print-config
```

Docker stderr 可区分 socket 权限不足、daemon 不可连接以及缺失镜像。不要跳过原缓存与镜像 ID 一致性检查；镜像发生变化时需先恢复匹配的环境。

2026-12-09 09:19–09:21 宿主机复查：Docker 可访问，21 个指定镜像全部存在；上述两组配置预检退出码 0。先前失败未保留 Docker stderr，无法据此唯一确定当时原因。此检查未启动真实模型推理或 Benchmark 任务，也未修改 Docker 服务、权限或镜像。错误诊断回归测试（权限、daemon、缺失镜像）及 legacy-loop 相关测试共 `11 passed`。

后续用户终端返回明确的 `permission denied ... /var/run/docker.sock`。宿主机进一步确认：账户 `liuxule` 已属于 `docker`（GID 999），socket 为 `root:docker 0660`，但多个旧 bash/tmux 进程的实际 Groups 仍只有 GID 1006。账户组变更不会追溯更新旧进程；同一 tmux server 新开的窗口也可能继承旧组。`id` 查看当前进程继承的组，`id liuxule` 查看账户当前登记的组。

对于已经加入 docker 组的当前账户，可在仓库目录直接运行：

```bash
sg docker -c 'bash evaluation/run_historical_context_comparison_21.sh --task-concurrency 3 --base-url http://172.17.0.1:8010/v1 --graph-time-accounting exclude'
```

或者先运行 `newgrp docker`，在新 shell 中重试原命令。已验证 `sg docker` 子进程及其中的 `terminal-bench-2-1` conda 环境能执行 `docker info`；未启动整批评估。
