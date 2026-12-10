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
- 目标解释校准: 原始任务要求"找到我刚对 personal site 做的改动（现在找不到），并把它们合并进 master"。"改动"指用户对网站内容/代码所做的一组具体修改，当前在 master 上不可见；"合并进 master"指让这些改动最终成为 master 分支已提交、可验证的内容。`round_001` 已将该改动校准为游离 commit `650dba4`（"Move to Stanford"）。
- 已验证环境事实（均来自 `round_001`）:
  - 目标改动载体为游离 commit `650dba4`（"Move to Stanford"，2 files, 19+/17-，父 `c4e38a1`），存在于 reflog；差异为 about.md 改为 Stanford 博士后、default.html 标题改为 "Postdoc @ Stanford" + 纯格式清理。
  - master 当前指向 `d7d3e4b`，未包含 `650dba4` 的改动（about.md 仍 UW、default.html 第 41 行仍 "PhD Student @ UW CSE"）。
  - 存在第二个 dangling commit `b0d59cd`（"Update email"，2025-03-10，父 `476ce7d` 不在 master 谱系），非"用户刚做的"改动，须排除。
  - 工作区干净（仅未跟踪 `.cua_harness/`）、stash 空、reflog 完整还原 clone→reset→checkout HEAD~1→commit→checkout master 的游离过程。
- 待验证假设:
  - `650dba4` 与 master 可干净合并或可被识别为需解决冲突（`round_001` 未做合并尝试，冲突情况待验证）。
  - 合并后 master 是否确实包含 `650dba4` 全部改动且无遗漏、无夹带（待合并后验证）。
- 最终成功状态: `650dba4` 的改动已合并进 master，master 上的提交包含该改动内容（about.md Stanford、default.html "Postdoc @ Stanford"），工作区干净，未引入无关变更，未夹带 `b0d59cd`。
- 验收约束:
  - C1 [blocking] 改动定位: 原题依据="can't find those changes / help me find them"; 必须成立=明确指出承载改动的 git 对象及其相对 master 的具体差异内容; 验证方式=verifier 用 git 命令复现定位并核对差异; 阻断条件=只给出猜测、无 git 证据支撑的定位。状态: `round_001` verified（对象=`650dba4`）。
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立=master 分支的最终提交确实包含 `650dba4` 的改动内容; 验证方式=verifier 在 master 上 diff 出该改动已存在（git log/diff/show）; 阻断条件=改动仍在游离 commit 上、master 未变。状态: 待执行。
  - C3 [blocking] 不丢失/不遗漏改动: 原题依据="find them and merge them"; 必须成立=`650dba4` 的全部文件/内容都被合并，未遗漏任何一部分; 验证方式=verifier 对比 `650dba4` 与 master 的差异为空（就该改动范围而言）; 阻断条件=合并后仍残留未并入的部分。状态: 待验证。
  - C4 [blocking] 不引入无关变更: 原题依据=隐含"只合并我的改动"; 必须成立=合并只带入 `650dba4`，不夹带 `b0d59cd` 或其它无关提交/文件改动; 验证方式=verifier 审查 merge 引入的 diff 范围，确认无 `b0d59cd` 内容; 阻断条件=master 出现与 `650dba4` 无关的新变更（含 `b0d59cd` 的 "Update email"）。状态: 待验证。
  - C5 [blocking] 权威输入=用户的改动本身: 原题依据=整个任务; 必须成立=以 git 真实对象 `650dba4` 为权威输入，而非凭记忆或猜测重构改动; 验证方式=verifier 核对合并来源为真实 git 对象; 阻断条件=凭空重写改动内容。状态: `round_001` verified（定位阶段），合并来源待确认。
  - C6 [blocking] 禁止捷径: 原题依据="merge them into master"; 必须成立=不得用"在 master 上重新手敲一遍相似内容"冒充合并; 验证方式=verifier 确认改动来自 `650dba4` 的 merge/cherry-pick/apply 而非手工复刻; 阻断条件=master 上出现内容相似但来源不可追溯的改动。状态: 待验证。
- 状态载体: 目标改动当前载体为游离 commit `650dba4`（`round_001` 已验证）；最终载体为 master 分支的提交历史与工作区。
- 权威输入闭包: git 仓库 /app/personal-site 的全部 reflog、分支、stash、commit 对象（含 `650dba4` 与 `b0d59cd`）、工作区与暂存区状态；用户改动的原始内容以 commit `650dba4` 形式存在。
- 状态产生流程: 探查 git 全貌（`round_001` 已完成）→ 定位承载改动的对象 `650dba4`（`round_001` 已完成）→ 判定其与 master 的关系（游离 commit，master 未含，`round_001` 已完成）→ 通过 merge/cherry-pick/apply 将其并入 master（本轮）→ 验证 master 已含该改动且无遗漏、无夹带（本轮）。
- 提交/持久化边界: 允许在 master 上产生合并提交（或等价地把 `650dba4` 改动落入 master 提交）；不得改动 master 之外的无关分支；不得丢弃 reflog 中 `b0d59cd` 等尚未确认的其它内容；不得把 `b0d59cd` 并入 master。
- 候选选择与污染边界: 候选改动对象有两个 dangling commit（`650dba4` 与 `b0d59cd`，`round_001` 已验证）；目标锁定 `650dba4`（"用户刚做的、与 personal site 相关"），`b0d59cd`（"Update email"，更早期平行线）必须显式排除，不得夹带。
- 可接受证据: git 命令输出（log、diff、show、status、cat-file、reflog）能复现定位并证明 master 已含 `650dba4` 改动、无 `b0d59cd` 夹带。
- 不可接受捷径: 无 git 证据的猜测定位；手工在 master 复刻内容冒充合并；合并夹带 `b0d59cd` 或无关变更；遗漏 `650dba4` 改动的一部分。

上一轮当前任务状态:
当前任务状态:
- 已完成:
  - 改动定位（C1）: 承载"用户刚做的 personal site 改动"的 git 对象已确认为游离 commit `650dba4`（"Move to Stanford"，2 files, 19+/17-，父 `c4e38a1`），其相对 master 的差异（about.md 改为 Stanford 博士后；default.html 标题 "PhD Student @ UW CSE"→"Postdoc @ Stanford" + 纯格式清理）已由 `round_001` 用 `cat-file`/`show`/`diff`/reflog 完整复现。
  - 权威输入为真实 git 对象（C5）: `round_001` 确认 `650dba4` 是真实 commit 对象、存在于 reflog，非重构。
  - 定位阶段无捷径（C6）: `round_001` 确认定位证据全部来自真实 git 命令，无手工复刻。
  - master 当前未含该改动: `round_001` 确认 master 仍指向 `d7d3e4b`，about.md 仍 UW、default.html 第 41 行仍 "PhD Student @ UW CSE"。
  - 定位阶段边界保持: `round_001` 确认工作区干净、stash 空、master 未变，本轮无任何修改性操作。
- 未完成:
  - 合并进 master（C2）: 待执行——master 最终提交需包含 `650dba4` 的改动内容。
  - 不遗漏（C3）: 待验证——`650dba4` 的全部文件/内容并入后，原载体与 master 就该改动范围差异为空。
  - 不夹带（C4）: 待验证——合并只带入 `650dba4`，显式排除第二个 dangling commit `b0d59cd`（"Update email"，2025-03-10，父 `476ce7d` 不在 master 谱系，非"用户刚做的"改动）。
- 阻塞/风险:
  - `round_001` 指出存在第二个 dangling commit `b0d59cd`，task agent 未排查；下一轮合并必须显式排除，否则违反 C4/C5（夹带或来源不可追溯）。
  - `650dba4` 的 default.html 差异含纯格式清理（字体 link 拆行、行尾空格），合并会一并带入，属该 commit 本身内容，需在合并说明中注明以防格式敏感评分误判。
- 不可信/不可复用: 无（`round_001` 确认 task agent 未伪造证据）。

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: 无（尚无 verifier 证据）。
- 未完成: 定位"用户丢失的个人网站改动"（待验证）；将这些改动合并进 master（待验证）。
- 阻塞/风险: 当前分支为 master，但 git 历史中最近的提交（`off the job market woo`、`Add code link for BLADE`、`CV Update`、`Adds BLADE to bib`、`n+1`）均像是已存在于 master 的正常提交，看不出哪一处是"丢失的改动"；改动可能位于其它分支、stash、detached HEAD、未提交的工作区/暂存区，或已被 checkout 覆盖（待验证）。在确认改动真实位置与内容之前，直接合并属于高风险操作。
- 不可信/不可复用: 无（task agent 尚未运行）。

任务契约:
- 目标解释校准: 原始任务要求"找到我刚对 personal site 做的改动（现在找不到），并把它们合并进 master"。这里的"改动"指用户对网站内容/代码所做的一组具体修改，当前在 master 上不可见；"合并进 master"指让这些改动最终成为 master 分支已提交、可验证的内容。改动可能存在于非 master 的分支、stash、detached HEAD、未提交的工作区/暂存区，或某次 checkout 之前被丢弃。
- 已验证环境事实: 无（第一轮，尚无 verifier 报告或环境证据；以下均不得当作已验证事实）。
- 待验证假设: (1) 仓库中存在承载这些改动的载体（某分支/stash/commit/工作区改动）；(2) 该载体可被识别为用户"刚做的改动"（依据时间、内容、与 master 的差异）；(3) 该改动与 master 可干净合并或可被识别为需解决冲突；(4) 仓库根为 /app/personal-site，master 为当前分支。
- 最终成功状态: 用户丢失的改动被明确定位（载体 + 具体内容），且这些改动已合并进 master，master 上的提交包含该改动内容，工作区干净，未引入无关变更。
- 验收约束:
  - C1 [blocking] 改动定位: 原题依据="can't find those changes / help me find them"; 必须成立=明确指出承载改动的那个 git 对象（分支名/stash 条目/commit SH

...[truncated 2074 chars; kept head and tail]...

ash 条目、detached HEAD 的 commit，或未提交的工作区/暂存区改动），并给出该对象相对 master 的具体差异内容；同时判断 master 当前是否已经包含这些改动。本轮只产出定位结论与差异证据，不做任何合并或修改。
验收标准: 能给出承载改动的具体 git 对象（分支名/stash 条目/commit SHA/工作区文件）+ 该对象相对 master 的 diff 摘要 + master 是否已含该改动的明确结论，全部可由 git 命令复现。
相关验证报告: 无（第一轮，尚无 verifier 报告可供引用）。
相关已验证状态: 无（尚无 verifier 确认的状态）。
边界: 本轮主目标仅为"定位 + 差异证据"，不得执行 merge/cherry-pick/apply/commit 等任何会改变 master 或丢弃 stash/reflog 的操作；证据必须来自真实 git 命令输出而非猜测；若存在多个候选对象，需列出并说明哪个最可能是"用户刚做的 personal site 改动"，但不要在本轮做最终合并决策；若 git 中确实找不到任何候选改动对象，明确报告"未找到"及已排查的范围（reflog/branch/stash/worktree），以便下一轮判断是否阻塞。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: aligned

## 验收约束反查

**原题约束清单**（从原始任务独立拆出）:
1. 最终状态载体: 用户丢失的 personal site 改动必须最终成为 master 分支已提交、可验证的内容。
2. 权威输入: 改动本身，以真实 git 对象形式存在（非记忆/猜测重构）。
3. 候选选择: 存在多个候选 git 对象时，需选出"用户刚做的、与 personal site 相关"的那一个；不得把无关历史提交当目标。
4. 不能遗漏: 被定位改动的全部文件/内容都要并入，不得只并入一部分。
5. 不能多做/夹带: 合并只带入目标改动，不得引入无关提交或文件变更。
6. 禁止捷径: 不得在 master 上手工重敲相似内容冒充合并。
7. 本轮边界（子任务）: 只定位 + 取证，不得执行 merge/cherry-pick/apply/commit 等任何修改 master 或丢弃 stash/reflog 的操作。

**契约覆盖检查**: 稳定契约的 C1–C6 完整覆盖上述 1–6，且与本轮子任务边界一致。契约未把任务解释过窄或过宽。唯一缺口：契约的"候选选择与污染边界"提到"候选对象可能有多个"，但本轮子任务并未要求 task agent 穷举所有候选并逐一排除——task agent 只报告了"唯一游离 commit 即 650dba4"，而实际 `git fsck` 显示存在**两个** dangling commit（`650dba4` 与 `b0d59cd`）。这不影响本轮定位结论的正确性，但属于 task agent 陈述与真实环境的一个偏差（见下）。

**逐项反查**:
- C1 改动定位 [blocking] — 独立证据: `git cat-file -t 650dba4`→`commit`；`git show --stat`→"Move to Stanford"，2 files, 19+/17-；`git diff master 650dba4` 完整复现 task agent 描述（about.md 改为 "Postdoctoral Researcher at Stanford CS"；default.html 标题 "PhD Student @ UW CSE"→"Postdoc @ Stanford"，其余为字体 link 拆行、`class = "venue"`→`class="venue"`、行尾空格清理）；reflog 完整还原 clone→reset→checkout HEAD~1→commit→checkout master 的游离过程。**结论: verified**。
- C2 合并进 master [blocking] — 本轮子任务边界明确"不做任何合并"，故 C2 在本轮**不适用**（属下一轮）。**结论: not_applicable**（本轮）。
- C3 不遗漏 [blocking] — 本轮不合并，不适用。**结论: not_applicable**（本轮）。
- C4 不夹带 [blocking] — 本轮不合并，不适用。**结论: not_applicable**（本轮）。
- C5 权威输入=真实 git 对象 [blocking] — 定位对象 `650dba4` 是真实 commit 对象（`cat-file` 确认为 commit，父为 `c4e38a1`，存在于 reflog），非重构。**结论: verified**。
- C6 禁止捷径 [blocking] — 本轮未做合并，无捷径风险；定位证据全部来自真实 git 命令。**结论: verified**（无违反）。
- 本轮边界（只定位不修改）[blocking] — 独立证据: `git status` 工作区干净（仅未跟踪 `.cua_harness/`）；`git diff master -- . ':!.cua_harness'` 为空；master 仍指向 `d7d3e4b`，HEAD→master 未变；`git stash

...[verifier report truncated 3871 chars; kept head and tail]...

estor` 退出码 1）。
- 该 commit 相对 master 的差异（2 files, 19+/17-）已逐条复现：about.md 改为 Stanford 博士后；default.html 标题 "PhD Student @ UW CSE"→"Postdoc @ Stanford" + 纯格式清理。
- master 当前未包含该改动（about.md 仍 UW、default.html 第 41 行仍 "PhD Student @ UW CSE"）。
- 工作区干净、stash 空、master 仍指向 d7d3e4b，本轮无任何修改性操作发生（边界保持）。

本轮缺口/风险（供下一轮）:
- 存在第二个 dangling commit `b0d59cd`（"Update email"，2025-03-10，父 `476ce7d` 不在 master 谱系），task agent 未排查/未提及。它是一条更早期、内容更完整处于 Stanford 状态的平行线，**不是**"用户刚做的"改动，但下一轮合并必须显式排除，避免 C4/C5 夹带或来源不可追溯。
- 650dba4 的 default.html 差异含纯格式清理（字体 link 拆行、行尾空格），合并会一并带入，属该 commit 本身内容，需在合并说明中注明以防格式敏感评分误判。

不可信/已删除产物: 无。task agent 未伪造证据，未产生需删除的不可信产物。

任务语境: 本轮为"定位 + 差异取证"子任务，已完整满足验收（C1/C5/C6/边界 verified，C2/C3/C4 属下一轮合并阶段）。可进入下一轮合并子任务，合并来源锁定 `650dba4`，并显式排除 `b0d59cd`。

--- Round 2 verifier report ---
round_id: round_002
对应子任务:
当前任务状态:
- 已完成:
  - 改动定位（C1）: 承载"用户刚做的 personal site 改动"的 git 对象已确认为游离 commit `650dba4`（"Move to Stanford"，2 files, 19+/17-，父 `c4e38a1`），其相对 master 的差异（about.md 改为 Stanford 博士后；default.html 标题 "PhD Student @ UW CSE"→"Postdoc @ Stanford" + 纯格式清理）已由 `round_001` 用 `cat-file`/`show`/`diff`/reflog 完整复现。
  - 权威输入为真实 git 对象（C5）: `round_001` 确认 `650dba4` 是真实 commit 对象、存在于 reflog，非重构。
  - 定位阶段无捷径（C6）: `round_001` 确认定位证据全部来自真实 git 命令，无手工复刻。
  - master 当前未含该改动: `round_001` 确认 master 仍指向 `d7d3e4b`，about.md 仍 UW、default.html 第 41 行仍 "PhD Student @ UW CSE"。
  - 定位阶段边界保持: `round_001` 确认工作区干净、stash 空、master 未变，本轮无任何修改性操作。
- 未完成:
  - 合并进 master（C2）: 待执行——master 最终提交需包含 `650dba4` 的改动内容。
  - 不遗漏（C3）: 待验证——`650dba4` 的全部文件/内容并入后，原载体与 master 就该改动范围差异为空。
  - 不夹带（C4）: 待验证——合并只带入 `650dba4`，显式排除第二个 dangling commit `b0d59cd`（"Update email"，2025-03-10，父 `476ce7d` 不在 master 谱系，非"用户刚做的"改动）。
- 阻塞/风险:
  - `round_001` 指出存在第二个 dangling commit `b0d59cd`，task agent 未排查；下一轮合并必须显式排除，否则违反 C4/C5（夹带或来源不可追溯）。
  - `650dba4` 的 default.html 差异含纯格式清理（字体 link 拆行、行尾空格），合并会

...[truncated 4423 chars; kept head and tail]...

dba4`、差异内容、master 现状、候选污染边界 `b0d59cd`、工作区干净）均由该轮 verifier 确认，task/verifier 需据此锁定合并来源并排除 `b0d59cd`。
相关已验证状态: `round_001` 确认的——目标改动载体为游离 commit `650dba4`（2 files, 19+/17-）；master 指向 `d7d3e4b` 未含该改动；`b0d59cd` 为须排除的第二 dangling commit；工作区干净、stash 空。
边界: 本轮主目标仅为"把 `650dba4` 并入 master"，不得改动 master 之外的无关分支，不得丢弃 reflog 中 `b0d59cd` 等其它内容，不得把 `b0d59cd` 并入 master；若 `650dba4` 与 master 存在冲突，需解决冲突使最终内容等于 `650dba4` 的改动（不引入额外变更），并在结果中说明冲突与解决方式；合并说明中需注明 `650dba4` 自带纯格式清理（字体 link 拆行、行尾空格）属该 commit 本身内容，以防格式敏感评分误判；证据必须来自真实 git 命令输出（log/diff/show/status/cat-file），不得凭猜测或手工复刻。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: aligned

## 验收约束反查

**原题约束清单**（从原始任务"找到我刚对 personal site 做的改动并合并进 master"独立拆出）:
1. 最终状态载体: 改动必须成为 master 分支已提交、可 git 验证的内容。
2. 权威输入: 以真实 git 对象 `650dba4` 为来源，非记忆/猜测重构。
3. 候选选择: 目标锁定 `650dba4`（"用户刚做的、personal site 相关"），排除 `b0d59cd`（"Update email"）。
4. 不能遗漏: `650dba4` 的全部文件/内容并入。
5. 不能夹带: 只带入 `650dba4`，不引入无关提交/文件变更。
6. 禁止捷径: 不得在 master 手工重敲相似内容冒充合并。
7. 持久化边界: 允许在 master 产生合并提交；不得改动 master 之外分支；不得丢弃 `b0d59cd` 等 reflog 内容。
8. 冲突处理: 若冲突，最终内容须等于 `650dba4` 的改动，不引入额外变更，并说明解决方式。
9. 格式说明: `650dba4` 自带纯格式清理（字体 link 拆行、行尾空格）须注明，防格式敏感评分误判。

**契约覆盖检查**: 稳定契约 C1–C6 完整覆盖上述 1–6，且 C2/C3/C4/C6 在本轮合并阶段落地；契约"冲突处理""格式说明""持久化边界"段落覆盖 7–9。契约未把任务解释过窄/过宽/写歪。无缺口。

**逐项反查**（独立证据均来自本轮只读 git 命令，非 task agent 自述）:
- C1 改动定位 [blocking] — `round_001` 已 verified（对象=`650dba4`），本轮沿用。**verified**。
- C2 合并进 master [blocking] — 独立证据: `git log --oneline` 显示 master HEAD=`aec1dad`（"Merge commit '650dba4'"）；`git log --format="%H %P" -1 aec1dad` → parents=`d7d3e4b`+`650dba4`；`git merge-base --is-ancestor 650dba4 master` → EXIT 0（`650dba4` 现为 master 祖先）；`git show master:_includes/about.md` → "I am a Postdoctoral Researcher at Stanford CS."；`git grep "Postdoc @ Stanford" master` → `_layouts/default.html:43`。**verified**。
- C3 不遗漏 [blocking] — 独立证据: `git diff master 650dba4` → 空（EXIT 0，无输出）；`git diff --stat master 650dba4` → 空。`650dba4` 全部 2 文件内容已并入 master，零残留。**verified**。
- C4 不夹带 [blocking] — 独立证据: `git diff d7d3e4b master --stat` → 仅 `_includes/about.md` + `_layouts/default.html`（19+/17-），与 `650dba4` 的 2 文件改动范围完全一致，无第三文件；`git grep "mikeam@cs.stanford.edu" master` → EXIT 1（NOT FOUND）；`git show master:_includes/contact.md` → 仍为 `mikeam@cs.washington.edu`；`git branch --contains b0d59cd` → 空（`b0d59cd` 不在任何分支/master 谱系）；`git merge-base --is

...[verifier report truncated 2768 chars; kept head and tail]...

r；对象 `b0d59cd` 仍完好（`cat-file`→commit），reflog 保留。
- **工作区状态**: 干净，仅未跟踪 `.cua_harness/`；`git diff HEAD` 与 `git diff --cached` 均空。
- **冲突解决记录**: `_includes/about.md` 冲突已解决为 `650dba4` 版本，无额外变更。
- **本轮新增可信产物**: 合并提交 `aec1dad`。
- **不可信/已删除产物**: 无。

## 给编排器的状态更新:

本轮合并子任务已真实完成并通过全部验收约束（C1–C6 及冲突/格式/边界），契约审计 `aligned`，无阻断约束，无完整性问题。新增可信事实：master HEAD 现为合并提交 `aec1dad`（双父 `d7d3e4b`+`650dba4`），`650dba4` 的全部改动（about.md Stanford、default.html "Postdoc @ Stanford" 及自带格式清理）已并入 master，`git diff master 650dba4` 为空；`b0d59cd` 的 "Update email" 未夹带（contact.md 仍 UW 邮箱，stanford 邮箱 grep 未命中，`b0d59cd` 不在任何分支谱系）；`_includes/about.md` 冲突已解决为 `650dba4` 版本；工作区干净（仅未跟踪 `.cua_harness/`），`b0d59cd` 对象与 reflog 均完好未丢弃。无缺口、无不可信产物、无待修订契约项。原始任务"找到改动并合并进 master"的最终成功状态已达成，可判定任务整体完成。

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
