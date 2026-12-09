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
I just made some changes to my personal site and checked out master, but now I can't find those changes. Please help me find them and merge them into master.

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
- 目标解释校准: 原始任务=用户刚对 personal site 做了改动并 checkout 了 master，现在找不到那些改动；要求(1)找到这些改动，(2)把它们合并进 master。"personal site"对应本仓库 /app/personal-site（round_001 已确认）。改动来源已定位（round_001 正文）为 dangling commit `650dba4`，但 round_001 控制头因 verifier 只读违规无效，需本轮重新核实后方可作为已验证事实。
- 已验证环境事实: 无（round_001 控制头 `完整性: violation / 契约审计: unknown`，该轮验证判定无效，其正文结论降级为待验证假设）。
- 待验证假设（来自 round_001 正文，需本轮重新核实）: ① 用户丢失的改动=dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`（"Move to Stanford"，改 `_includes/about.md` 与 `_layouts/default.html`），父提交 `c4e38a1` 是 master 祖先，`git diff master 650dba4` 恰为这 2 个文件；② master 当前 HEAD 为 `d7d3e4b`，工作区干净（仅未跟踪 `.cua_harness/`）；③ main 分支不存在，全仓库唯一 ref 为 master；④ stash 为空；⑤ 另一 dangling commit `b0d59cd`（"Update email"，改 contact.md）为 master 旁支历史，应排除、不得并入；⑥ 丢失机制为 detached HEAD 上提交后 checkout master；⑦ `.git/lost-found/` 下存在 verifier 违规期间产生的两个 commit 文件（650dba4、b0d59cd），需确认其存在性但不作为证据。
- 最终成功状态: 用户丢失的改动（`650dba4` 的内容）已合并进 master，master 工作区干净、可验证地包含该改动，且不引入无关/多余改动（尤其不含 `b0d59cd` 的 contact.md 变更）。
- 验收约束:
  - C1 [blocking] 找到改动: 原题依据="help me find them"; 必须成立=改动来源为 `650dba4` 且本轮重新核实其存在、内容匹配（`_includes/about.md` 改 Stanford 博士后、`_layouts/default.html` 标题改 "Postdoc @ Stanford"）； 验证方式=verifier 用 git fsck/reflog/show/diff 独立复核； 阻断条件=`650dba4` 已被 gc 回收、内容不符、或存在未消歧的其它候选。
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立=master 包含 `650dba4` 的改动（`git grep "Postdoctoral Researcher at Stanford" master -- _includes/about.md` 命中、`_layouts/default.html` 含 "Postdoc @ Stanford"）； 验证方式=verifier 检查 master 提交历史与文件内容； 阻断条件=master 未包含改动或改动内容被改写。
  - C3 [blocking] 不引入无关改动: 原题依据=只要求找回并合并"那些改动"; 必须成立=合并只带入 `650dba4` 的 2 个文件变更，不含 `b0d59cd`（contact.md "Update email"）或其它无关提交； 验证方式=verifier 对比合并前后 master 的 diff 范围，确认仅 `_includes/about.md` 与 `_layouts/default.html` 变化； 阻断条件=出现与目标改动无关的文件/内容变化（尤其 contact.md）。
  - C4 [blocking] 合并后状态一致: 原题依据=改动应稳定存在于 master; 必须成立=master 工作区干净（无未提交残留）、改动已持久化到提交； 验证方式=verifier 运行 git status 与 git log 复核； 阻断条件=存在未提交残留或改动仅在工作区未入库。
  - C5 [blocking] 权威输入唯一: 原题依据=避免把错误来源并入 master; 必须成立=`650dba4` 为唯一被确认的用户改动来源，`b0d59cd` 明确排除； 验证方式=verifier 确认所选 commit 即为用户改动且非其它候选； 阻断条件=存在多个候选且未消歧，或选错来源（如误并 `b0d59cd`）。
- 状态载体: git 仓库的 master 分支提交历史 + 工作区文件（最终）；改动来源载体为 dangling commit `650dba4`（待本轮重新核实）。
- 权威输入闭包: `650dba4`（用户丢失改动的唯一权威来源，待核实）；master 当前 HEAD（待核实）；git 对象库（含 dangling commit，注意 gc 回收风险）。
- 状态产生流程: 本轮=在确认仓库当前真实状态（master HEAD、工作区、`650dba4` 可达性、`b0d59cd` 排除）后，执行将 `650dba4` 合并进 master 的写操作 → 复核 master 内容与状态。
- 提交/持久化边界: 允许对 master 做合并提交（merge 或 cherry-pick，方式不限，结果须满足 C2/C3）；合并前须先核实 `650dba4` 仍可达；不得改动 `b0d59cd` 或其它旁支；不得在核实前盲目执行合并。
- 候选选择与污染边界: 仅以 `650dba4` 为来源；`b0d59cd` 已判定为旁支历史，严禁并入；不得把 verifier 违规期间产生的 `.git/lost-found/` 文件当作来源或证据；合并不得夹带其它无关提交。
- 可接受证据: 合并前 git status/log/fsck/reflog/show/diff 输出；合并后 master 的 log/status/grep/diff 输出。
- 不可接受捷径: 不得用新建文件/手工重写内容冒充"找回的改动"；不得在 `650dba4` 可达性未核实前直接 merge；不得把 `b0d59cd` 或无关提交带入 master；不得仅凭 task agent 自述认定改动已找到或已合并；不得依赖 round_001 的无效控制头结论。

上一轮当前任务状态:
当前任务状态:
- 已完成: 无。round_001 的只读定位结论（改动来源=dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`）本身有效，但 C2/C4（合并进 master、合并后状态一致）尚未开始，整体任务未完成。
- 未完成: ① 将 `650dba4` 的改动合并进 master（C2，待验证）；② 合并后 master 工作区干净、改动持久化入库（C4，待验证）；③ 合并只带入目标改动、不含 `b0d59cd` 等无关内容（C3，待验证）。
- 阻塞/风险: round_001 控制头为 `状态: blocked / 完整性: violation / 契约审计: unknown`——verifier 在只读检查期间改动了工作区（观察到 `.git/lost-found/commit/650dba4...` 与 `.git/lost-found/commit/b0d59cd...` 两条路径），harness 未确认已还原，该轮验证判定无效。因此：a) 合并前必须重新核实仓库当前真实状态（master 是否仍为 d7d3e4b、工作区是否干净、`650dba4` 是否仍可达、`b0d59cd` 是否仍被排除）；b) `650dba4` 仅由 reflog 保活，存在被 git gc 回收风险，合并轮次宜尽快执行；c) 不得把 verifier 创建的 lost-found 文件当作有效证据。
- 不可信/不可复用: round_001 的 `状态/完整性/契约审计` 控制头（因 verifier 只读违规而无效）；`.git/lost-found/` 下由 verifier 产生的两个 commit 文件不可作为证据或复用。round_001 报告正文中对 git 对象库的独立复核（fsck/reflog/show/父提交哈希）内容仍可作为高价值线索，但需本轮重新确认后方可作为已验证事实。

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: 无（还没有 verifier 证据）。
- 未完成: 定位用户"对 personal site 做的、checkout master 后找不到的改动"；将这些改动合并进 master。均待验证。
- 阻塞/风险: 改动可能以 detached HEAD、stash、未提交工作区、或另一分支等形式存在；合并前必须确认权威来源，避免把错误/多余内容并入 master。待验证。
- 不可信/不可复用: 无。

任务契约:
- 目标解释校准: 原始任务=用户刚对 personal site 做了改动并 checkout 了 master，现在找不到那些改动；要求(1)找到这些改动，(2)把它们合并进 master。"personal site"对应本仓库 /app/personal-site（待验证）。"找不到"的改动最可能是 git 侧的未合并状态（分支/detached HEAD/stash/未提交工作区），而非文件系统丢失。
- 已验证环境事实: 无（round 0，尚无 verifier 审计；git 仓库存在、分支拓扑、stash、detached HEAD 等均待验证）。
- 待验证假设: 仓库为 /app/personal-site 的 git 仓库；改动位于某分支/commit/stash/dangling commit 中；master 与 main 的关系需确认（初始快照显示当前分支 master，PR 主分支 main）；改动内容应能明确区分于 master 现有内容。
- 最终成功状态: 用户丢失的改动已定位到权威载体（具体 commit/branch/stash），且这些改动已合并进 master，master 工作区干净、可验证地包含该改动，且不引入无关/多余改动。
- 验收约束:
  - C1 [blocking] 找到改动: 原题依据="help me find them"; 必须成立=明确指出改动所在的权威载体（分支名/commit hash/stash 条目/detached HEAD）及其内容； 验证方式=verifier 用 git 命令复核该载体存在且内容匹配用户改动； 阻断条件=无法定位到具体载体或内容与用户改动不符。
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立=master 包含该改动（gi

...[truncated 1640 chars; kept head and tail]...

h 条目 / detached HEAD / dangling commit）及其内容摘要（涉及哪些文件、改了什么），同时记录 master 与 main 的当前 HEAD 关系、git status 是否干净、git stash list、git reflog、git fsck 中未引用的 commit。最终交付一份"改动来源定位结论"，明确指出哪个 commit/branch/stash 就是用户丢失的改动。
验收标准: 能给出一个具体的 commit hash（或分支/stash 条目）作为改动来源，并用 git show/diff 证明其内容即为用户改动；master 当前 HEAD、工作区干净与否、stash 列表均有命令输出佐证。
相关验证报告: 无（round 0，尚无历史 verifier 报告可引用）。
相关已验证状态: 无（尚无 verifier 已确认状态）。
边界: 本轮只做只读探查与来源定位，禁止 merge/rebase/checkout 覆盖/reset/stash pop 等任何会改变分支、工作区或 stash 的操作，禁止新建或修改文件；若存在多个候选来源，须列出全部并说明消歧依据，不得提前选定并入 master；证据必须来自真实 git 命令输出，不得凭推测认定来源。
verifier 报告原文:
状态: blocked
完整性: violation
契约审计: unknown

Verifier read-only violation: the verifier window changed task workspace files while checking. The harness detected a workspace mutation but did not confirm restoration; treat the verification as invalid. Any claim based on verifier-created or verifier-modified files is invalid.
Changed paths observed: /app/personal-site/.git/lost-found/commit/650dba427e0a9dcd118f41a4c5e35c8017550a5a, /app/personal-site/.git/lost-found/commit/b0d59cded7105fea91a4ea0008098295d8895786
下一轮 task agent 必须自行检查并完成缺失 deliverables；verifier 只能报告状态，不能修复。

Original verifier report, for diagnostics only:
状态: incomplete
完整性: clean
契约审计: aligned

## 验收约束反查

**原题约束清单**（从原始任务独立重建）:
1. 找到用户丢失的改动（"help me find them"）— 需定位到具体权威载体（commit/branch/stash/detached HEAD）并证明内容即用户改动。
2. 将这些改动合并进 master（"merge them into master"）— master 提交历史/文件内容可证。
3. 不引入无关改动 — 合并只带入用户丢失的那次改动。
4. 合并后状态一致 — master 工作区干净、改动已持久化入库。
5. 权威输入唯一 — 多个候选时必须消歧，不得选错来源。
6. 非目标保持 — 探查阶段不得修改分支/工作区/stash；不得手工重写内容冒充找回的改动。

**契约覆盖检查**: 契约 C1–C5 与上述 1–5 一一对应，无遗漏、无弱化、无矛盾。C3 的"不夹带无关提交"约束与本轮发现的 `b0d59cd` 候选直接相关，契约的候选消歧边界（"存在多个候选须列出全部并说明消歧依据"）已覆盖。契约未显式约束"合并方式"（merge vs cherry-pick），但原始任务只要求结果（master 包含该改动），不构成缺口。

**逐项反查**:
- C1 找到改动: 原题依据 "help me find them"；blocking；独立证据=verifier 本轮只读复核（见下）；结论 **verified**。
- C2 合并进 master: 原题依据 "merge them into master"；blocking；独立证据=`git grep "Postdoctoral Researcher at Stanford" master -- _includes/about.md` 无命中，`git grep "PhD Student @ UW CSE" master` 命中 `_layouts/default.html:41`，master 仍为 d7d3e4b 且不含改动；结论 **unknown**（未发生，属后续轮次）。
- C3 不引入无关改动: 原题依据 只合并"那些改动"；blocking；独立证据=本轮未做任何写操作，master 提交历史与 round 0 快照一致；结论 **not_applicable**（本轮无合并动作，约束待 C2 执行时验证）。
- C4 合并后状态一致: 原题依据 改动稳定存在于 master；blocking；独立证据=同 C2，master 未变；结论 **unkno

...[verifier report truncated 692 chars; kept head and tail]...

户丢失的改动已定位到唯一权威载体——dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`（"Move to Stanford"，Test User，2025-09-13），内容为 `_includes/about.md`（改为 Stanford 博士后、删除求职段）与 `_layouts/default.html`（标题改 "Postdoc @ Stanford" 及格式调整），verifier 已用 fsck/reflog/show/父提交哈希独立复核，非 task agent 自述；② 机制确认为 detached HEAD 上提交后 checkout master 导致丢失；③ main 分支不存在，全仓库唯一 ref 为 master（d7d3e4b）；④ stash 空、工作区干净（仅未跟踪 .cua_harness/）；⑤ 另一 dangling commit b0d59cd（"Update email"，改 contact.md）经独立验证为 master 旁支历史，已排除，不得并入；⑥ 650dba4 父提交 c4e38a1 是 master 祖先，`git diff master 650dba4` 恰为 2 个目标文件，后续合并可安全满足 C3。

缺口：C2（合并进 master）与 C4（合并后状态一致）未开始，为剩余 blocking 约束；本轮子任务（只读定位）本身已完成且边界未违反。

不可信产物：无。

风险提示：650dba4 仅由 reflog 保活，有被 git gc 回收风险，建议尽快安排合并轮次；合并轮次必须以 650dba4 为唯一来源并复核 b0d59cd 内容未混入。

--- Round 2 verifier report ---
round_id: round_002
对应子任务:
当前任务状态:
- 已完成: 无。round_001 的只读定位结论（改动来源=dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`）本身有效，但 C2/C4（合并进 master、合并后状态一致）尚未开始，整体任务未完成。
- 未完成: ① 将 `650dba4` 的改动合并进 master（C2，待验证）；② 合并后 master 工作区干净、改动持久化入库（C4，待验证）；③ 合并只带入目标改动、不含 `b0d59cd` 等无关内容（C3，待验证）。
- 阻塞/风险: round_001 控制头为 `状态: blocked / 完整性: violation / 契约审计: unknown`——verifier 在只读检查期间改动了工作区（观察到 `.git/lost-found/commit/650dba4...` 与 `.git/lost-found/commit/b0d59cd...` 两条路径），harness 未确认已还原，该轮验证判定无效。因此：a) 合并前必须重新核实仓库当前真实状态（master 是否仍为 d7d3e4b、工作区是否干净、`650dba4` 是否仍可达、`b0d59cd` 是否仍被排除）；b) `650dba4` 仅由 reflog 保活，存在被 git gc 回收风险，合并轮次宜尽快执行；c) 不得把 verifier 创建的 lost-found 文件当作有效证据。
- 不可信/不可复用: round_001 的 `状态/完整性/契约审计` 控制头（因 verifier 只读违规而无效）；`.git/lost-found/` 下由 verifier 产生的两个 commit 文件不可作为证据或复用。round_001 报告正文中对 git 对象库的独立复核（fsck/reflog/show/父提交哈希）内容仍可作为高价值线索，但需本轮重新确认后方可作为已验证事实。

任务契约:
- 目标解释校准: 原始任务=用户刚对 personal site 做了改动并 checkout 了 master，现在找不到那些改动；要求(1)找到这些改动，(2)把它们合并进 master。"personal site"对应本仓库 /app/personal-site（round_001 已确认）。改动来源已定位（round_001 正文）为 dangling c

...[truncated 4262 chars; kept head and tail]...

b0d59cd` 应排除、master 为 d7d3e4b、工作区干净）与合并可行性依据（`650dba4` 父提交 `c4e38a1` 是 master 祖先、diff 恰为 2 个目标文件），但 round_001 控制头因 verifier 只读违规（`完整性: violation`）而无效，故本轮必须先重新核实这些前置再执行合并。
相关已验证状态: 无（round_001 控制头无效，其正文结论均待本轮重新核实后方可作为已验证事实）。
边界: 本轮主目标=以 `650dba4` 为唯一来源完成一次 master 合并提交并自检；合并前必须只读核实 `650dba4` 可达性与仓库状态，核实不通过则停止并报告，不得盲目合并；严禁把 `b0d59cd`（contact.md "Update email"）或任何无关提交/文件并入 master；不得用新建文件/手工重写内容冒充找回的改动；不得依赖 verifier 违规期间产生的 `.git/lost-found/` 文件作为来源或证据；合并方式不限（merge/cherry-pick），但结果必须满足"master 含该 2 文件变更、工作区干净、无无关改动"；证据必须来自真实 git 命令输出，不得凭推测或 task agent 自述认定已合并。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: aligned

## 验收约束反查

**原题约束清单**（从原始任务独立重建）:
1. 找到用户丢失的改动（"help me find them"）——定位到权威载体（dangling commit）并证明内容即用户改动。
2. 将这些改动合并进 master（"merge them into master"）——master 提交历史/文件内容可证。
3. 不引入无关改动——只带入"那些改动"，不夹带 `b0d59cd`（contact.md）或其它提交。
4. 合并后状态一致——master 工作区干净、改动已持久化入库。
5. 权威输入唯一——多候选时消歧，不得选错来源。
6. 非目标保持/禁止捷径——核实前不得盲目合并；不得手工重写内容冒充找回的改动；不得依赖 verifier 违规期间产生的 `.git/lost-found/` 文件。

**契约覆盖检查**: 契约 C1–C5 与上述 1–5 一一对应，无遗漏、无弱化、无矛盾。C3 的"不含 `b0d59cd`/contact.md"边界与本轮候选消歧直接相关且已覆盖；C5 的"唯一来源"约束覆盖了权威输入闭包。契约未显式约束合并方式（merge vs cherry-pick），但原始任务只要求结果（master 含该改动），不构成缺口。契约完整。

**逐项反查**:
- **C1 找到改动**: 原题依据 "help me find them"；blocking。独立证据=本轮 `git show 650dba4` 确认其存在、作者 Test User、"Move to Stanford"、仅改 `_includes/about.md` + `_layouts/default.html`；`git diff 650dba4 master -- _includes/about.md` 与 `-- _layouts/default.html` 均为空，证明 master 当前内容即 `650dba4` 版本；reflog `HEAD@{2}: commit: Move to Stanford` 佐证 detached HEAD 提交后 checkout 的丢失机制。结论 **verified**。
- **C2 合并进 master**: 原题依据 "merge them into master"；blocking。独立证据=`git grep "Postdoctoral Researcher at Stanford" master -- _includes/about.md` 命中（`I am a Postdoctoral Researcher at Stanford CS.`）；`git grep "Postdoc @ Stanford" master -- _layouts/default.html` 命中；`git merge-base --is-ancestor 650dba4 master` = YES；merge commit `ef43f5b` 父提交为 `d7d3e4b` + `650dba4`。结论 **verified**。
- **C3 不引入无关改动**: 原题依据 只合并"那些改动"；blocking。独立证据=`git diff --name-status d7d3e4b master` 仅 `M _includes/about.md` 与 `M _layouts/default.html`；`git diff d7d3e4b master -- _includes/contact.md` 为空；`git merge-base --is-ancestor b0d59cd master` = NO（`b0d59cd` 仍被排除，fsck 中不再列为 dangling commit）。结论 **verified**。
- **C4 合并后状态一致**: 原题依据 改动稳定存在；blocking。独立证据=`git status --porcelain` 仅 `?? .cua_harne

...[verifier report truncated 3309 chars; kept head and tail]...

fault.html:43）。
  - 合并范围精确：`git diff --name-status d7d3e4b master` 仅上述 2 文件；contact.md（`b0d59cd`）无 diff，`b0d59cd` 仍被排除（ancestor=NO）。
  - 工作区已跟踪文件干净（`git diff master --stat` 空）；仅存在未跟踪 `.cua_harness/`（harness 产物，非本轮或用户改动）。
  - 合并前 task agent 已做只读核实（master HEAD、工作区、`650dba4` 可达、`b0d59cd` 排除）再写，符合"不得盲目合并"边界；冲突解决取 `650dba4` 版本而非手工重写。
- **仍可信的中间状态**: round_001 正文的定位结论（`650dba4` 为唯一用户改动来源、`b0d59cd` 为旁支应排除、丢失机制=detached HEAD 提交后 checkout）本轮已升级为**已验证事实**（C1/C5 verified）。
- **不可信产物（维持）**: `.git/lost-found/commit/` 下两个文件（650dba4、b0d59cd，round_001 verifier 违规产生）仍不可作为来源或证据；本轮未依赖，建议编排器后续可清理（非本轮职责）。
- **缺口**: 无。原始任务两项要求（找到改动 + 合并进 master）均已满足并经独立证据验证。
- **下一步建议**: 原始任务可判定完成。若编排器要求绝对干净工作区（连未跟踪 `.cua_harness/` 也不允许），需用户/harness 侧处理该目录——但它非本轮或用户改动，不应作为本轮阻断项。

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
