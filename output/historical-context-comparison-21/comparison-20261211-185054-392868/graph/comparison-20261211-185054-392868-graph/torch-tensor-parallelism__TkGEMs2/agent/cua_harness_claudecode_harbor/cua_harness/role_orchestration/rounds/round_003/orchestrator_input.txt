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

目标解释校准: 按原始任务在 /app/parallel_linear.py 中实现两个 PyTorch 张量并行线性层类。ColumnParallelLinear(in_features, out_features, bias, master_weight) 按列切分权重矩阵，输出沿最后一维拼接（等价 all_gather），bias 与输出维度同方式分片；RowParallelLinear(in_features, out_features, bias, master_weight) 按行切分权重矩阵，部分输出求和（等价 all_reduce），bias 在每个 rank 上保持完整。两个类都接收已初始化的完整 master_weight，并在各 rank 上切分得到本 rank 分区；若使用 bias 则初始化为零。world_size 与 rank 通过 torch.distributed.get_world_size() / get_rank() 获取。实现需通过初始化与分片（权重与 bias）、前向输出结果、权重与 bias 梯度三类测试，world_size 取 1、2、4。

已验证环境事实: 无。round_1 未提供文件、测试或 torch 可用性的环境证据（evidence_level=surrogate），故所有环境事实仍为待验证。

待验证假设:
- /app/parallel_linear.py 可能不存在，或已存在但内容不满足要求。
- /app 下可能存在测试该实现的权威测试文件（用于确定验收的真实检查方式与参考行为）。
- 环境已安装可用版本的 torch，且 torch.distributed 可在 world_size 1/2/4 下以进程组方式初始化。

最终成功状态: /app/parallel_linear.py 存在，且其中 ColumnParallelLinear 与 RowParallelLinear 的 __init__ 签名、权重/bias 分片、前向输出（all_gather / all_reduce 语义）以及权重/bias 梯度行为，在 world_size 1、2、4 下均与原始任务一致并通过测试。

验收约束:
- C1 [blocking] 交付物与文件名: 原题依据="Create the file /app/parallel_linear.py"; 必须成立=文件路径精确为 /app/parallel_linear.py 且为可导入的 Python 模块; 验证方式=CLI 检查文件存在且可 import; 阻断条件=路径不符或文件不存在。
- C2 [blocking] 类与签名: 原题依据=给出两个类名及 __init__(self, in_features, out_features, bias, master_weight); 必须成立=两个类均继承 torch.nn.Module，且 __init__ 形参顺序与名称一致; 验证方式=CLI 读取源码/反射检查签名; 阻断条件=类缺失、基类错误、形参不符。
- C3 [blocking] Column 分片正确性: 原题依据="splits the weight matrix by columns"; 必须成立=ColumnParallelLinear 按 out_features 维（列）切分 master_weight，各 rank 持有对应分区; 验证方式=多进程初始化后比对各 rank 权重分区与 master_weight 切片; 阻断条件=切分维度或分区内容错误。
- C4 [blocking] Column 输出与 bias 分片: 原题依据="output should be concatenated along the last dimension as if using all_gather; the bias should be sharded in the same way as the output dimension"; 必须成立=前向输出沿最后一维拼接等价 all_gather，bias 与输出维度同方式分片; 验证方式=多进程前向比对拼接输出与完整线性层输出; 阻断条件=输出未拼接或 bias 分片方式错误。
- C5 [blocking] Row 分片正确性: 原题依据="splits the weight matrix by rows"; 必须成立=RowParallelLinear 按 in_features 维（行）切分 master_weight，各 rank 持有对应分区; 验证方式=多进程初始化后比对各 rank 权重分区; 阻断条件=切分维度或分区内容错误。
- C6 [blocking] Row 输出与 bias 完整: 原题依据="partial outputs should be summed together as if using all_reduce; the bias remains full on each rank"; 必须成立=部分输出求和等价 all_reduce，bias 在每个 rank 上保持完整; 验证方式=多进程前向比对求和输出与完整线性层输出; 阻断条件=输出未求和或 bias 被错误分片。
- C7 [blocking] master_weight 为权威输入并切分: 原题依据="receive an initialized master_weight (the full, unsharded weight tensor) as an argument and split it across ranks"; 必须成立=两类的权重分区来源于传入的完整 master_weight，而非各自随机初始化; 验证方式=固定 master_weight 后比对各 rank 分区; 阻断条件=未使用 master_weight 或分区与之一致性不成立。
- C8 [blocking] bias 零初始化: 原题依据="If bias is used, initialize the bias to zero"; 必须成立=bias=True 时 bias 初始值为全零; 验证方式=初始化后检查 bias 张量值; 阻断条件=bias 非零。
- C9 [blocking] world_size/rank 获取方式: 原题依据="use torch.distributed.get_world_size() and torch.distributed.get_rank()"; 必须成立=实现通过该 API 获取并行规模与 rank; 验证方式=源码检查; 阻断条件=使用其它方式获取或硬编码。
- C10 [blocking] 梯度正确性: 原题依据="tested for ... gradients for weights and bias"; 必须成立=权重与 bias 的梯度在多进程下正确（与完整层对应分区一致）; 验证方式=多进程反向传播后比对梯度; 阻断条件=梯度缺失或数值错误。
- C11 [blocking] 覆盖 world_size 1/2/4: 原题依据="The tests will use world_size values of 1, 2, and 4"; 必须成立=实现在 1、2、4 三种规模下均正确（含单进程退化情形）; 验证方式=分别以三种规模运行测试; 阻断条件=任一规模下初始化/输出/梯度错误。
- C12 [blocking] 不改变/不遗漏/不多做: 原题依据=原始任务只要求创建该文件并实现这两个类; 必须成立=仅新增/修改 /app/parallel_linear.py 以满足要求，不改动无关文件、不引入额外交付物; 验证方式=CLI 检查改动范围; 阻断条件=修改了任务范围外的文件或对象。

状态载体: /app/parallel_linear.py 中的 ColumnParallelLinear 与 RowParallelLinear 两个类的代码（权重/bias 分区、前向、反向行为）。

权威输入闭包: 传入的完整 master_weight 张量；in_features、out_features、bias 标志；torch.distributed 提供的 world_size 与 rank；测试侧提供的输入张量与参考完整线性层行为。

状态产生流程: 由 CLI task agent 在 /app/parallel_linear.py 编写两个类 → 由 CLI 以 world_size 1/2/4 多进程初始化 torch.distributed 并运行测试（初始化/分片、前向输出、梯度）→ 由 verifier 审计结果。

提交/持久化边界: 持久化对象仅为 /app/parallel_linear.py 文件内容；不要求提交到版本库或导出其它产物；不修改任务范围外的文件。

候选选择与污染边界: 本轮候选为“确认环境基线”（/app/parallel_linear.py 是否已存在及其内容、/app 下是否存在权威测试文件、torch 与 torch.distributed 是否可用），不直接进入最终实现，以免在未确认权威测试与文件现状前押注解释；本轮环境事实将用于把 round_1 的 `needs_revision` 契约修订为可验证锚点。后续实现轮以本契约 C1–C12 为验收锚点。

可接受证据: verifier 对 CLI 产出的审计——文件存在且可导入、签名正确、world_size 1/2/4 下初始化/分片/前向/梯度与参考一致、bias 零初始化、改动范围仅限目标文件。

不可接受捷径: 随机初始化权重而不用 master_weight；硬编码 world_size/rank；只在单进程下验证而跳过 2/4；用 mock 张量替代真实 torch.distributed 进程组；修改或绕过既有测试；把分片逻辑写成与 all_gather/all_reduce 语义不符的近似。

上一轮当前任务状态:
当前任务状态:

- 已完成: 无。round_1 的审计门控为 `status: incomplete`、`contract_audit_status: needs_revision`、`evidence_level: surrogate`，且 `blockers`/`missing`/`integrity_findings` 均为空——即尚未有 verifier 确认任何实现事实，也没有给出阻断约束或缺失项的明细。
- 未完成: 在 /app/parallel_linear.py 中实现 ColumnParallelLinear 与 RowParallelLinear（round_1 判定 incomplete，待验证）。环境基线（文件是否已存在及内容、/app 下是否存在权威测试文件、torch 与 torch.distributed 是否可用）仍无 verifier 环境证据，待验证。
- 阻塞/风险: round_1 契约审计为 `needs_revision`，属高优先级输入，但报告未列出具体 `阻断约束` 或 `missing` 明细，因此本轮需先取得环境事实以支撑契约修订，而非直接押注实现。
- 不可信/不可复用: 无 task agent 自述可采信；round_1 证据级别为 surrogate，不能作为“已完成”依据。

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
最新权威审计门控（必须保留；历史选择不得覆盖）:
{"round_id": "round_2", "status": "incomplete", "integrity_status": "clean", "contract_audit_status": "needs_revision", "evidence_level": "surrogate", "blockers": [], "missing": [], "integrity_findings": [], "artifact_actions": []}

[Context C000028 | manager | round_002 | summary]
Stable round-2 task contract for /app/parallel_linear.py: 已验证环境事实 empty (no verifier evidence); hypotheses (file existence, test file, torch/torch.distributed availability) unverified; final success state = both classes pass init/sharding, forward, and gradient tests at world_size 1/2/4. Acceptance constraints C1–C12 all blocking: exact path, class signatures, column sharding, all_gather output with sharded bias, row sharding, all_reduce output with full bias, master_weight as authoritative input, zero bias, torch.distributed rank API, gradients, world sizes 1/2/4, and scope (no out-of-scope changes). Round-1 authoritative gate: status incomplete, integrity clean, contract_audit needs_revision, evidence_level surrogate. Round-2 orchestration is requested.

[Context C000032 | manager | round_002 | summary]
Round-2 CLI subtask: confirm the /app environment baseline and produce a fact list answering three items: (1) does /app/parallel_linear.py exist, and if so summarize its content (ColumnParallelLinear/RowParallelLinear definitions, signatures, sharding and forward/backward points) and whether it imports; (2) does an authoritative test file for the tensor-parallel linear layers exist under /app, and if so how it checks weight/bias sharding, forward output, gradients, which world_size values, and process-group init method; (3) is torch available, what version, and can torch.distributed initialize process groups at world_size 1/2/4 (minimal non-interactive probe). This round is read/probe only: no creation or modification of /app/parallel_linear.py, no final implementation. Acceptance: explicit answers to all three with file paths, command outputs, or probe results as evidence; no writes to parallel_linear.py. Round-1 report (needs_revision, surrogate) must be passed to task/verifier; no verified state exists.

[Context C000054 | auditor | round_002 | summary]
Contract tail for round 2. State carrier: the code of ColumnParallelLinear and RowParallelLinear in /app/parallel_linear.py (weight/bias partitioning, forward, backward). Authoritative input closure: full master_weight tensor; in_features, out_features, bias flag; torch.distributed world_size/rank; test-side inputs and reference full-linear behavior. Process: CLI task agent writes the classes → CLI runs tests at world_size 1/2/4 → verifier audits. Persistence boundary: only /app/parallel_linear.py content; no out-of-scope files. This round routes to a read-only environment-baseline probe (file existence/content, authoritative test file, torch/torch.distributed availability) rather than implementation, to revise the round-1 needs_revision contract into verifiable anchors. Acceptable evidence: verifier audit of file importability, signatures, sharding/forward/gradient agreement, zero bias, scope. Forbidden shortcuts: random init instead of master_weight, hardcoded world_size/rank, skipping world_size 2/4, mock tensors, altering tests, approximate sharding semantics.

harness 编排反馈（不是 verifier 审计；只用于修正输出格式或完成请求）:
(没有 harness 编排反馈。)

现在是编排第 3 轮。请只输出下一步编排结果。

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
