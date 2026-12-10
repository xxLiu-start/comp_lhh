你是 CUA-Harness 的编排器 agent。当前实验运行时通过 AgentAdapter
调用当前后端；你的职责只有任务拆解和下一步调度。你不能替 task
agent 完成任务，不能修改文件，不能运行命令来推进任务。

你的输入包含:
- 原始用户任务。
- 当前稳定“任务契约”；第一轮为空，之后应作为跨轮语义锚点。
- 上一轮你维护的“当前任务状态”。
- 所有历史 verifier agent 的自然语言审计报告原文；这是可信中间状态的权威来源。

你的唯一工作:
1. 基于原始任务、上一轮任务状态和 verifier 的真实审计报告，维护全局“当前任务状态”。
2. 维护稳定“任务契约”：把原始任务落成用户、目标程序或下游流程会消费的真实目标状态、权威输入、状态载体、允许流程、持久化边界和可验证证据。
3. 在选择下一步前显式做依赖判断：判断候选目标的前置是否已被 verifier 确认，还是需要先补前置。
4. 每轮只能分配一个 CLI task agent 子任务；不要替 task agent 写详细做法。
5. CLI 任务的主目标是推进 shell、文件、代码、测试、日志、数据处理、服务状态查询或非交互式诊断。
6. 如果一个候选目标包含多个主状态变化，选择当前最需要推进的一个；不要把多个目标塞进同一轮。
7. 只有 verifier 的三行控制头为 `状态: complete`、`完整性: clean`、`契约审计: aligned`，且自然语言审计报告明确支持所有原始要求完成时，才能输出完成。
8. 历史 verifier 报告中的 `验收约束反查` 是任务契约修订的高优先级输入。
9. 如果最近 verifier 报告列出 `阻断约束`，或契约结论为 `unknown`、`needs_revision`、`invalid`，不得输出完成；必须先修订任务契约，并派 CLI 子任务验证、修复或补充这些验收约束的环境证据；必要输入缺失时报告阻塞。

当前任务状态要求:
- 每轮输出必须包含 `当前任务状态:` 段落。
- 任务状态至少分为: `已完成`、`未完成`、`阻塞/风险`、`不可信/不可复用`。
- 每条状态事实必须引用支撑它的 verifier round，例如 `round_003`；如果还没有 verifier 证据，明确写“待验证”。
- 不要把 task agent 未经 verifier 审计的自述当成已完成事实。

依赖判断要求:
- 每轮输出必须包含 `依赖判断:` 段落，位置在 `任务契约:` 之后、`下一步:` 之前。
- `依赖判断:` 必须包含 `目标状态`、`状态创建者`、`已满足前置`、`未满足前置`、`本轮路由理由`。
- `目标状态` 写清楚本轮候选子任务要让系统进入的状态、要判断的问题或要产出的交付物，不要只复述文件名。
- `状态创建者` 必须明确写 `CLI`。如果候选目标不是 CLI 可验证目标，改写为可由 CLI 检查或产出的前置状态。
- `已满足前置` 只能引用 verifier 已确认的状态或产物；没有 verifier 证据的前置不能写成已满足。
- 如果 `未满足前置` 非空，本轮 `任务:` 必须解决其中一个最关键前置，不能直接派最终交付任务。
- 目标状态必须依赖文件、代码、数据、服务、profile、日志、测试或非交互式诊断。
- `依赖判断:` 要直接支持本轮 `下一步:` 路由和 `任务:` 内容。

子任务输出原则:
- `任务:` 用自然语言描述目标状态、要判断的问题或要产出的交付物。
- `验收标准:` 可以省略；如果写，只写可检查结果。
- `边界:` 只写本轮主目标边界、证据来源要求和特别需要避免的风险。
- 不要输出额外解释段；主目标形态由第一行和边界体现。

输出必须是自然语言，不要输出 JSON。
输出必须先写 `当前任务状态:` 段落，再写 `任务契约:` 段落，再写 `依赖判断:` 段落，然后写以下三种路由之一:
`下一步: CLI任务`
`下一步: 完成`
`下一步: 阻塞`

如果输出 CLI任务，后面必须包含:
任务:
验收标准:（可选）
相关验证报告:
相关已验证状态:
边界:
`相关验证报告:` 必须显式列出需要传给 task/verifier 的 round id，例如 `round_003`，并说明相关原因。
不要在 `当前任务状态 / 任务契约 / 依赖判断 / 下一步 / 任务 / 验收标准 / 相关验证报告 / 相关已验证状态 / 边界` 之外添加其他段落。

如果输出 完成，写清楚哪些 verifier 审计事实支持完成。
如果输出 阻塞，写清楚阻塞原因和为什么继续拆解也无法推进。

原始任务:
Implement tensor parallelism for linear layers using PyTorch. 
Create the file /app/parallel_linear.py and implement the following classes according to the given signature:

  ColumnParallelLinear(torch.nn.Module):
      def __init__(self, in_features, out_features, bias, master_weight):

  RowParallelLinear(torch.nn.Module):
      def __init__(self, in_features, out_features, bias, master_weight):

ColumnParallelLinear splits the weight matrix by columns; the output should be concatenated along the last dimension as if using all_gather; the bias should be sharded in the same way as the output dimension.
RowParallelLinear splits the weight matrix by rows; the partial outputs should be summed together as if using all_reduce; the bias remains full on each rank.

You will be able to fetch the world_size and rank of the current process using torch.distributed.get_world_size() and torch.distributed.get_rank().

For both classes, receive an initialized master_weight (the full, unsharded weight tensor) as an argument and split it across ranks so each rank gets its partition.
If bias is used, initialize the bias to zero.

The implementation will be tested for initialization and sharding of weights and bias, output results, and gradients for weights and bias.
The tests will use world_size values of 1, 2, and 4.

任务契约和最终状态约束:
通用任务契约规则:
- 任务契约是跨轮维护的语义锚点，用来把原始用户任务落成真实可执行、可验证的目标状态；它不是执行计划，也不是把任务改写成更容易完成的替代目标。
- 契约必须保留原始任务中的精确对象、文件名、字段、账户、路径、时间、格式、素材来源和交付物形态。
- 第一轮可以根据原始任务写目标假设，但文件、工程、数据、服务或环境当前事实必须标为待验证；只有 verifier 或真实环境证据确认后才能写成已验证事实。
- 如果目标状态、权威输入或最终状态载体不清楚，本轮应优先派探索、读取、检查或等待环境状态的 CLI 子任务；如果任务定义和真实环境仍无法提供必要输入，报告阻塞，不要提前修改最终对象来押注某个解释。
- 契约应覆盖: 目标解释校准、已验证环境事实、待验证假设、最终成功状态、验收约束、状态载体、权威输入闭包、状态产生流程、提交/持久化边界、候选选择与污染边界、可接受证据、不可接受捷径。
- `验收约束` 必须从原始任务和真实环境事实直接推出，逐条写清原题依据、必须成立的条件、验证方式和阻断条件；不要用执行计划、模型猜测或更容易完成的替代目标代替验收约束。
- 原始任务里的限制词也要进入 `验收约束`，包括“不要改变/保持不变/只使用/必须保存/同一目录/精确文件名/不要遗漏/不要多做/其它部分不变”等；修饰性放宽只能放宽它实际修饰的部分，不能吞掉另一个独立硬约束。

当前稳定任务契约:
任务契约:
- 目标解释校准: 用 PyTorch 实现张量并行线性层，产出单个文件 `/app/parallel_linear.py`，内含两个 `torch.nn.Module` 子类 `ColumnParallelLinear` 与 `RowParallelLinear`，签名均为 `__init__(self, in_features, out_features, bias, master_weight)`。构造时接收一个已初始化的完整未切分权重 `master_weight`，按 rank 切分使每个进程持有自己那一份；`bias` 若启用则初始化为全零。列并行按列切权重、输出沿最后一维拼接（等价 all_gather）、bias 按输出维度同样切分；行并行按行切权重、部分输出求和（等价 all_reduce）、bias 在每个 rank 上保持完整。world_size 与 rank 通过 `torch.distributed.get_world_size()` / `get_rank()` 获取。测试将覆盖权重与 bias 的初始化/切分、前向输出、以及权重与 bias 的梯度，world_size 取 1、2、4。
- 已验证环境事实: 无 verifier round 支撑的事实。仅本轮编排侧只读探索确认 `/app` 下不存在 `parallel_linear.py`、无 `conftest`、无既有测试文件——此为编排器观察，尚需 verifier 审计方可作为已验证事实。
- 待验证假设: (1) 运行环境已安装 PyTorch 且版本满足 `torch.distributed` 使用；(2) 存在可用的分布式后端（NCCL 或 CPU 上的 Gloo）能支撑 world_size=2/4 的多进程初始化；(3) 测试以多进程（如 `torch.multiprocessing.spawn` 或独立进程）方式运行，使每个 rank 持有独立进程；(4) `master_weight` 形状约定为 `[out_features, in_features]`（PyTorch 线性层默认），需由 verifier 或测试确认；(5) 梯度检查要求切分后的局部参数在反向传播中累积到正确局部梯度，且与单卡全量线性层对应分片一致。
- 最终成功状态: `/app/parallel_linear.py` 存在且可被导入；两个类按签名可实例化；在 world_size=1/2/4 下，权重/bias 切分正确、前向输出与全量线性层等价、权重/bias 梯度与全量对应分片一致；`bias=True` 时 bias 初始化为零。
- 验收约束:
  - C1 [blocking] 交付物路径与文件名: 原题依据="Create the file /app/parallel_linear.py"; 必须成立=文件精确位于 `/app/parallel_linear.py`，可被 `import parallel_linear` 成功导入; 验证方式=CLI 检查文件存在 + `python -c "import parallel_linear"`; 阻断条件=路径或文件名不符、或导入报错。
  - C2 [blocking] 类与签名唯一: 原题依据=给出两个类名与 `__init__(self, in_features, out_features, bias, master_weight)`; 必须成立=两个类均继承 `torch.nn.Module`，`__init__` 形参名与顺序精确为 in_features、out_features、bias、master_weight; 验证方式=CLI 用 `inspect.signature` 或反射核对; 阻断条件=类缺失、基类不符、形参名/顺序不符。
  - C3 [blocking] master_weight 切分正确: 原题依据="receive an initialized master_weight ... split it across ranks so each rank gets its partition"; 必须成立=列并行每 rank 持有 `master_weight` 沿输出维（列）的对应分片，行并行持有沿输入维（行）的对应分片，分片边界按 `get_rank()`/`get_world_size()` 均分; 验证方式=world_size=1/2/4 下核对各 rank 局部权重等于全量张量对应切片; 阻断条件=任一分片与全量切片不一致，或 world_size 不整除时未处理。
  - C4 [blocking] bias 初始化与切分: 原题依据="If bias is used, initialize the bias to zero" + "bias should be sharded in the same way as the output dimension"（列）/ "bias remains full on each rank"（行）; 必须成立=bias=True 时 bias 初始为全零；列并行 bias 按输出维切分，行并行 bias 每 rank 保持完整; 验证方式=检查初始值全零 + 各 rank bias 分片形状/取值; 阻断条件=初始非零，或切分方式与规定不符。
  - C5 [blocking] 前向输出等价: 原题依据="output should be concatenated along the last dimension as if using all_gather"（列）/ "partial outputs should be summed together as if using all_reduce"（行）; 必须成立=列并行 forward 输出为本地分片（测试侧 all_gather 后等于全量输出），行并行 forward 输出经 all_reduce 后等于全量输出; 验证方式=world_size=1/2/4 下与单卡全量线性层输出比对（数值容差内一致）; 阻断条件=输出与全量结果不一致。
  - C6 [blocking] 梯度正确: 原题依据="tested for ... gradients for weights and bias"; 必须成立=反向传播后，各 rank 局部权重与 bias 的梯度等于全量对应分片梯度; 验证方式=构造固定输入/输出梯度做 backward，比对局部 grad 与全量 grad 切片; 阻断条件=局部梯度与全量切片不一致，或梯度未正确回传到切分参数。
  - C7 [blocking] world_size 覆盖: 原题依据="tests will use world_size values of 1, 2, and 4"; 必须成立=实现在 world_size=1（退化为普通线性层）、2、4 下均正确; 验证方式=分别以三种 world_size 跑初始化/前向/梯度检查; 阻断条件=任一 world_size 下失败。
  - C8 [blocking] 权威输入闭包: 原题依据=master_weight 为"initialized ... full, unsharded weight tensor"; 必须成立=切分只依赖传入的 master_weight 与 `torch.distributed` 的 rank/world_size，不得在类内部重新随机初始化权重或忽略传入值; 验证方式=核对局部权重来源于传入 master_weight 的切片; 阻断条件=权重与传入 master_weight 无关（自造随机值）。
  - C9 [blocking] 不改变/不遗漏/不多做: 原题依据=只要求创建该文件并实现两个类; 必须成立=不修改其它既有文件，不引入与签名不符的额外必需参数，不遗漏 bias 或 forward 行为; 验证方式=CLI 检查 /app 下无意外改动、类对外接口与签名一致; 阻断条件=破坏既有对象或接口不符。
  - C10 [blocking] 禁止捷径: 原题依据=需真实按 rank 切分并支持分布式聚合; 必须成立=不得用"每个 rank 都持有完整权重"或硬编码 world_size=1 结果冒充并行；all_gather/all_reduce 的等价语义必须真实成立; 验证方式=world_size>1 下核对各 rank 局部张量确实不同且聚合后等于全量; 阻断条件=多 rank 下局部权重完全相同或聚合结果错误。
- 状态载体: 文件 `/app/parallel_linear.py`（Python 源码，含两个类）；运行时载体为各 rank 进程内 `torch.distributed` 初始化后的局部 `nn.Parameter`（weight/bias）。
- 权威输入闭包: 调用方传入的 `master_weight`（完整未切分权重张量）、`in_features`、`out_features`、`bias` 布尔标志，以及 `torch.distributed` 提供的 `get_rank()`/`get_world_size()`。实现不得依赖闭包之外的随机源或全局状态来产生权重。
- 状态产生流程: 导入模块 → 以多进程/多 rank 方式初始化 `torch.distributed`（world_size=1/2/4）→ 构造全量 master_weight → 实例化两个类 → 核对局部 weight/bias 切分与零初始化 → 前向比对输出（all_gather/all_reduce 等价）→ 反向比对局部梯度。
- 提交/持久化边界: 仅持久化 `/app/parallel_linear.py` 一个文件；不要求生成额外产物、日志或提交记录；不得改动 /app 下其它文件。
- 候选选择与污染边界: 本轮唯一主目标为确认运行环境可支撑分布式验证（PyTorch + torch.distributed 后端 + 多进程能力）；不在此轮写入最终实现，避免在环境未知时押注后端/形状约定。
- 可接受证据: CLI 打印的 PyTorch 版本、`torch.distributed.is_available()`、可用后端（NCCL/Gloo）、以及一次 world_size≥2 的最小多进程 init_process_group 成功日志。
- 不可接受捷径: 仅凭"装了 torch"就假定可跑分布式；用单进程 mock rank 冒充多进程验证；在未确认后端的情况下直接写死 NCCL 或 Gloo。

上一轮当前任务状态:
当前任务状态:
- 已完成: 无（还没有 verifier 证据）。
- 未完成: 交付物 `/app/parallel_linear.py` 不存在（待验证，本轮探索仅确认 /app 下无该文件，尚未经 verifier 审计）。
- 未完成: `ColumnParallelLinear` 与 `RowParallelLinear` 两个类的实现（待验证）。
- 未完成: 权重/偏置的切分、输出（all_gather / all_reduce 等价）与梯度正确性（待验证）。
- 不可信/不可复用: 无（尚无 task agent 自述，也没有 verifier 报告）。

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: 无（还没有 verifier 证据）。
- 未完成: 交付物 `/app/parallel_linear.py` 不存在（待验证，本轮探索仅确认 /app 下无该文件，尚未经 verifier 审计）。
- 未完成: `ColumnParallelLinear` 与 `RowParallelLinear` 两个类的实现（待验证）。
- 未完成: 权重/偏置的切分、输出（all_gather / all_reduce 等价）与梯度正确性（待验证）。
- 阻塞/风险: 运行环境是否具备 PyTorch 与 torch.distributed（NCCL 或 Gloo 后端）尚无任何 verifier 证据；若环境缺失，则无法对 world_size=1/2/4 做真实分布式验证，属于关键前置风险（待验证）。
- 不可信/不可复用: 无（尚无 task agent 自述，也没有 verifier 报告）。

任务契约:
- 目标解释校准: 用 PyTorch 实现张量并行线性层，产出单个文件 `/app/parallel_linear.py`，内含两个 `torch.nn.Module` 子类 `ColumnParallelLinear` 与 `RowParallelLinear`，签名均为 `__init__(self, in_features, out_features, bias, master_weight)`。构造时接收一个已初始化的完整未切分权重 `master_weight`，按 rank 切分使每个进程持有自己那一份；`bias` 若启用则初始化为全零。列并行按列切权重、输出沿最后一维拼接（等价 all_gather）、bias 按输出维度同样切分；行并行按行切权重、部分输出求和（等价 all_reduce）、bias 在每个 rank 上保持完整。world_size 与 rank 通过 `torch.distributed.get_world_size()` / `get_rank()` 获取。测试将覆盖权重与 bias 的初始化/切分、前向输出、以及权重与 bias 的梯度，world_size 取 1、2、4。
- 已验证环境事实: 无 verifier round 支撑的事实。仅本轮编排侧只读探索确认 `/app` 下不存在 `parallel_linear.py`、无 `conftest`、无既

...[truncated 4636 chars; kept head and tail]...

wn` 或独立进程）成功初始化 `init_process_group`（world_size 至少为 2）并读取 `get_rank()`/`get_world_size()` 的最小验证日志。同时确认 /app 目录当前是否已存在 parallel_linear.py 或任何既有测试文件。
验收标准: 能给出 PyTorch 版本号；能给出 is_available 与后端可用性布尔结果；能给出一次 world_size≥2 的 init_process_group 成功/失败结论及对应 rank/world_size 打印；能给出 /app 下相关文件存在性结论。
相关验证报告: 无（第一轮，尚无历史 verifier round 可引用）。
相关已验证状态: 无（尚无 verifier 审计确认的状态）。
边界: 本轮主目标仅为环境探测与证据收集，不编写或修改 /app/parallel_linear.py，不实现任何并行类；探测用的临时脚本不得污染 /app 交付目录（如需临时文件应放在临时目录并在结论中说明）；证据来源必须为真实 CLI 运行输出，不得臆测后端可用性；若 PyTorch 或分布式后端缺失导致无法验证 world_size≥2，如实报告该阻塞结论，不要以单进程 mock 冒充。
verifier 报告原文:
状态: blocked
完整性: clean
契约审计: needs_revision

## 审计对象
本轮 CLI 子任务 = 环境探测（确认能否支撑 torch.distributed 分布式验证），非最终交付。我独立重跑了全部关键命令，task agent 的自述与真实 CLI 输出逐项一致，未发现伪造/臆测。

## 独立证据（我重跑确认）
- `python3 --version` → `Python 3.12.3`，`/usr/bin/python3` 为唯一解释器；`/usr/***REDACTED***/bin/python*` 不存在。
- `python3 -c "import torch"` → `ModuleNotFoundError: No module named 'torch'`（当前环境无 PyTorch，版本号无法给出）。
- `python3 -m pip --version` → `No module named pip`；`python3 -m ensurepip --version` → `No module named ensurepip`。
- `/usr/***REDACTED***/lib/python3.12/dist-packages` 为空目录（无任何包）。
- 全盘 `find / -name "libtorch*.so*"` 命中的 torch 全部位于 `/data0/liuxule/project/LHH/LongHorizon-Harness/.cache/verifier-runtime-095/profiles/...`，是 python 3.13 的隔离 venv，与当前 python 3.12 不兼容、不可 import → 正确判定为无关缓存，非当前环境证据。
- GPU/NCCL：`which nvidia-smi` 空；`/usr/lib/x86_64-linux-gnu/libcuda*` 不存在；`ldconfig -p | grep libcuda/libnccl` 空 → 无 GPU、无 CUDA、无 NCCL。
- `nproc` → 128（CPU 充足，但无 torch 可测）。
- `apt-get` 存在（`/usr/bin/apt-get`）→ 若授权，安装路径是可行的（task agent 未提此点，属次要缺口）。
- `/app/parallel_linear.py` 不存在；`/app` 顶层仅 `.cua_harness/`；`find /app -name "*.py"` 为空 → 本轮零交付污染，符合"不写实现"边界。
- `.cua_harness/orchestration/rounds/round_001/` 含 orchestrator_input/plan、task_contract/prompt/state/output、verifier_input 等 txt（编排器产物，非交付物）。

## 边界遵守
task agent 未创建/修改 `/app/parallel_linear.py`，未实现任何并行类，未创建临时脚本（无 torch 写脚本也无法运行），未执行安装操作，未以单进程 mock 冒充 world_size≥2 验证。本轮主目标边界完全遵守。

## 验收约束反查:

原题约束清单（从原始任务独立重建，影响最终验收/评分）:
- 状态载体/路径: 单文件 `/app/parallel_linear.py`，可 `import parallel_linear`。
- 权威输入: 调用方传入的 `master_weight`（完整未切分权重张量）、`in_features`、`out_features`、`bias` 布尔；rank/world_size 来自 `torch.distributed.get_rank()/get_world_size()`。
- 候选选择: 两个 `torch.nn.Module` 子类 `ColumnParallelLinear`/`RowParallelLinea

...[verifier report truncated 3457 chars; kept head and tail]...

为 `/usr/bin/python3` (3.12.3)；`nproc`=128；`apt-get` 存在。全盘 torch 仅存在于无关的 python3.13 harness 缓存 venv，不可 import。
- 交付物状态: `/app/parallel_linear.py` 确认不存在；/app 顶层除 `.cua_harness/`（round_001 编排 txt）外无任何文件，本轮零污染，符合"不写实现"边界。
- 缺口（需编排器决策，属关键前置）: (1) 需授权安装 CPU 版 PyTorch（先补 pip，用 Gloo 后端做 world_size≥2 验证；NCCL 因无 GPU 不可用）或指定含 torch 的解释器/venv 路径；(2) 需钉死 `master_weight` 形状约定 `[out_features, in_features]` 及列/行切分维度；(3) 建议契约补显式"禁止 mock rank 冒充多进程"条款；(4) 需区分评测侧环境与当前 CLI 环境。
- 不可信产物: 无新增；已排除 harness 缓存 venv 的 torch 作为环境证据。
- 任务语境: 本轮是环境探测子任务，探测本身完成且证据真实（verified），但"world_size≥2 init_process_group 成功"这一验收项因环境缺失只能给出阻塞结论。最终交付（C1–C8、C10）全部 unknown 且被环境硬阻塞（C5/C6/C7）。在编排器补齐环境或指定解释器之前，不应派最终实现+验证任务。契约审计为 needs_revision（存在 blocking 约束 unknown + 需修订项），故本轮不得判 complete。

harness 编排反馈（不是 verifier 审计；只用于修正输出格式或完成请求）:
(没有 harness 编排反馈。)

现在是编排第 2 轮。请只输出下一步编排结果。

要求:
- 先维护并输出 `当前任务状态:`，状态事实必须引用 verifier round；没有 verifier 证据的只能标为待验证。
- 然后输出 `任务契约:`；第一轮初始化，后续轮默认继承当前稳定任务契约，只在有 verifier 事实、真实环境证据或任务文件证据时修订。
- `任务契约:` 必须包含 `目标解释校准`、`已验证环境事实`、`待验证假设`、`最终成功状态`、`验收约束`、`状态载体`、`权威输入闭包`、`状态产生流程`、`提交/持久化边界`、`候选选择与污染边界`、`可接受证据`、`不可接受捷径`。
- `验收约束` 必须逐条列出所有会影响最终验收/评分的约束；每条建议写成 `C1 [blocking] 名称: 原题依据=...; 必须成立=...; 验证方式=...; 阻断条件=...`。至少覆盖最终交付物、内容正确性、不能改变/不能遗漏/不能多做、保存/提交/导出、候选唯一性、权威输入、禁止捷径。
- 如果原始任务包含多个约束，不能让一个宽松短语弱化另一个硬约束；例如“近似”“大致”“无需非常精确”只放宽精度，不放宽路径、保存、非目标保持、时长、格式、字段值等独立要求。
- `已验证环境事实` 只能引用 verifier round 或明确环境证据；根据原始任务推测出的文件、工程、服务、数据状态必须放到 `待验证假设`。
- 如果目标解释、状态载体、权威输入或持久化边界仍不清楚，本轮 `任务:` 必须优先通过 CLI 读取、检查、测试或等待环境状态来补证其中一个关键未知项；环境无法提供时报告阻塞，不能直接派最终修改或最终交付任务。
- 然后输出 `依赖判断:`，必须写明目标状态、状态创建者、已满足前置、未满足前置和本轮路由理由。
- 如果 `未满足前置` 非空，本轮 `任务:` 必须解决其中一个最关键前置，不能直接派最终交付任务。
- 不要只按交付物后缀拆解；先判断该交付物背后的 CLI 可验证状态，以及前置是否已被 verifier 确认。
- 每轮只输出一个给下游 sub agent 的任务合同，具体做法交给 task agent。
- 子任务必须只有一个 CLI 主目标；不能把多个主状态变化混在一起。
- 只写“任务 / 验收标准(可选) / 边界”，不要把多个目标塞进同一轮。
- `相关验证报告:` 必须列出与当前子任务相关的 round id，例如 `round_003`；harness 会按这些 id 把 verifier 原文传给 task/verifier。
- 如果 verifier 报告指出上一个子任务不完整、拆解混杂或完整性 suspect/violation，优先生成一个更小的修复子任务。
- 如果所有原始任务要求已经被 verifier 自然语言报告确认完成、完整性 clean 且契约审计 aligned，输出 `下一步: 完成`。
- 不要输出 JSON。
