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
- 目标解释校准: 用户刚对 personal site 做了改动,随后 checkout 到 master,现在在 master 上找不到这些改动。目标是:先定位这些改动的真实载体,再以 git 操作把它们合并进 master,使 master 包含这些改动,同时不丢失、不臆造、不引入无关改动。
- 已验证环境事实: (round_001 因完整性 violation 未产生可信已验证事实。仅 harness 初始 git 快照可作线索:当前分支 master、git 用户 Test User、存在未跟踪目录 `.cua_harness/`、最近提交含 "off the job market woo" 等;该快照未经可信 verifier 审计,只作线索)。
- 待验证假设:
  - 改动最可能承载于 dangling commit `650dba4`("Move to Stanford",父 `c4e38a1`,涉及 `_includes/about.md`、`_layouts/default.html`)——来自 round_001 诊断报告,因 violation 待重新只读确认。
  - 另一游离对象 `b0d59cd`("Update email",Mike Merrill)为 clone 带入的旧历史、非用户本次改动——待重新只读确认排除。
  - 仓库为 git 仓库,位于 `/app/personal-site`;工作区干净、无 stash、无其它本地/远程分支、无独立 worktree、HEAD 非 detached——待重新只读确认。
  - 这些改动尚未进入 master 的任何提交——待重新只读确认。
- 最终成功状态: master 分支包含用户所指的那些 personal site 改动(正确内容、正确文件),且从真实来源安全合并而来而非手工重做;非目标文件不被改动。
- 验收约束:
  - C1 [blocking] 定位真实来源: 原题依据="can't find those changes"; 必须成立= 明确找到承载改动的 git 对象/分支/stash/worktree/工作区并给出可复核证据,且候选唯一性成立(甄别出"用户刚做的改动"); 验证方式= 只读 CLI 检查 git status/stash list/branch -a/reflog/worktree list/fsck 并比对文件内容; 阻断条件= 未找到真实来源或候选不唯一就进行合并。
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立= 这些改动最终存在于 master 分支; 验证方式= 合并后在 master 上核对目标文件内容与来源一致; 阻断条件= master 仍缺少这些改动。
  - C3 [blocking] 内容正确且不丢失: 必须成立= 合并后内容等于用户原始改动,不遗漏、不篡改; 验证方式= 与来源逐文件 diff; 阻断条件= 出现内容缺失或与来源不一致。
  - C4 [blocking] 不引入无关改动: 必须成立= 只合并用户所指改动,不夹带其它无关修改; 验证方式= 合并后 diff 范围仅限目标改动; 阻断条件= 出现与用户改动无关的文件变化。
  - C5 [blocking] 权威输入: 必须成立= 以 git 仓库真实状态为权威输入,不依赖用户记忆或猜测; 验证方式= 所有结论来自 CLI 读取的 git 状态; 阻断条件= 基于臆测执行合并。
  - C6 [blocking] 禁止捷径: 必须成立= 不得手工重新编辑文件来"模拟"改动,须从真实 git 来源恢复; 验证方式= 合并操作来自 git cherry-pick/merge/stash apply 等真实来源; 阻断条件= 改动是手敲而非从来源恢复。
  - C7 [blocking] 完整性/只读纪律: 原题依据=round_001 完整性 violation; 必须成立= 本轮定位复核必须严格只读,不得改动工作区或 .git 内任何对象; 验证方式= 复核前后 git status 与关键对象 hash 不变,不产生 lost-found 等副作用文件; 阻断条件= 复核过程再次改动工作区导致验证无效。
- 状态载体: git 仓库 `/app/personal-site`;承载改动的具体对象(round_001 诊断指向 dangling commit `650dba4`)待重新只读确认。
- 权威输入闭包: git 仓库对象与引用(status、stash、branch、reflog、worktree、fsck、log、diff、cat-file)。
- 状态产生流程: 先只读定位并确认来源 → 确认来源与 master 的关系及候选唯一性 → 以 git 操作把来源改动合并进 master → 逐文件核对结果。
- 提交/持久化边界: 定位阶段严格只读;合并阶段允许对 master 执行 git cherry-pick/merge 等恢复操作;不改动与用户改动无关的文件;不删除来源(合并后是否清理来源需保守处理)。
- 候选选择与污染边界: 若存在多个候选来源,须按时间、内容、分支名/作者甄别哪一个才是"用户刚做的改动",避免把无关游离对象误合并;`.cua_harness/` 为 harness 产物,不视为用户改动;round_001 诊断中 `b0d59cd` 的排除结论须重新独立确认。
- 可接受证据: 只读 CLI 输出的 git status/stash list/branch -a/reflog/worktree list/fsck/cat-file/log/diff,以及来源 commit 与 master 的差异;合并后 master 上目标文件内容与来源一致的证据。
- 不可接受捷径: 手工重敲改动内容;未定位来源直接合并;把 harness 目录或无关游离对象当作用户改动;在来源未确认前删除 stash/分支/commit;复核过程中改动工作区。

上一轮当前任务状态:
当前任务状态:
- 已完成: (无 — round_001 控制头为 `状态: blocked / 完整性: violation / 契约审计: unknown`,verifier 窗口在检查期间改动了工作区文件,验证被判无效,故 round_001 不产生任何可信已完成事实)。
- 未完成:
  - C1 定位真实来源:待验证。round_001 嵌入的原始报告(仅供诊断)声称来源为 dangling commit `650dba4`("Move to Stanford",父提交 `c4e38a1`,改动 `_includes/about.md` 与 `_layouts/default.html`),但因完整性 violation,该结论尚不可作为已验证事实。
  - C2 合并进 master:待验证,尚未执行。
  - C3 内容逐字一致 / C4 不夹带无关改动 / C6 从真实来源恢复:待验证,尚未执行。
- 阻塞/风险:
  - round_001 完整性 violation:verifier 改动了 `.git/lost-found/commit/650dba4...` 与 `.git/lost-found/commit/b0d59cd...` 两个路径;harness 未确认已还原。任何基于 verifier 创建/修改文件的结论均无效,需重新以只读方式独立复核来源。
  - 来源候选唯一性(round_001 诊断报告称 `b0d59cd` 为旧 clone 历史、应排除)尚未经可信 verifier 确认,存在误合并风险。
- 不可信/不可复用:
  - round_001 的 C1 定位结论(含 `650dba4` 为来源、`b0d59cd` 排除、文件清单与 diff 范围)因完整性 violation 标记为不可信,不可直接用于合并;须以新的只读复核替代。

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: (无 verifier 证据,尚无任何已确认事实)
- 未完成:
  - 定位用户在 personal site 上"已丢失"的改动究竟落在哪里(待验证)。
  - 将这些改动合并进 master(待验证)。
- 阻塞/风险:
  - 改动可能位于未跟踪文件、stash、detached HEAD、其它分支、reflog 或 worktree 中;尚未确认,存在误判风险(待验证)。
- 不可信/不可复用: (无)

任务契约:
- 目标解释校准: 用户刚对 personal site 做了改动,随后 checkout 到 master,现在在 master 上找不到这些改动。目标是:先定位这些改动的真实载体,再把它们合并进 master,使 master 包含这些改动,同时不丢失、不臆造、不引入无关改动。
- 已验证环境事实: (第一轮无 verifier 报告,仅有 harness 提供的初始 git 快照:当前分支 master、git 用户 Test User、存在未跟踪目录 `.cua_harness/`、最近提交含 "off the job market woo" 等;此快照未经 verifier 审计,只能作为线索,不作为已验证事实)。
- 待验证假设:
  - 改动可能存在于:未提交的工作区改动、git stash、detached HEAD 提交、其它本地/远程分支、reflog、或独立 worktree。
  - 仓库为 git 仓库,位于 `/app/personal-site`。
  - 这些改动尚未进入 master 的任何提交。
- 最终成功状态: master 分支包含用户所指的那些 personal site 改动(以正确内容、正确文件形式),且这些改动是从其真实来源安全合并而来,而非手工重做;非目标文件不被改动。
- 验收约束:
  - C1 [blocking] 定位真实来源: 原题依据="can't find those changes"; 必须成立= 明确找到承载这些改动的 git 对象/分支/stash/worktree/工作区,并给出可复核证据; 验证方式= CLI 检查 git status/stash list/branch -a/reflog/worktree list 并比对文件内容; 阻断条件= 未找到真实来源就进行合并。
  - C2 [blocking] 合并

...[truncated 1711 chars; kept head and tail]...

d 的 dangling commit)、以及独立 worktree(git worktree list)。据此判断这些改动最可能落在哪个载体、该载体与 master 的关系,以及候选来源是否唯一。本轮只做定位与证据收集,不执行任何合并、恢复或删除。
验收标准: 输出一份定位结论,指明承载用户改动的具体 git 载体(含 ref/stash 序号/commit hash/分支名/worktree 路径),并附支撑该结论的 CLI 证据;若存在多个候选,列出每个候选及其与 master 的差异,并给出最可能是"用户刚做的改动"的候选及理由。
相关验证报告: (无 verifier round 可用;本轮为初始化定位轮,依据 harness 提供的初始 git 快照线索)。
相关已验证状态: (无 verifier 已确认状态;初始 git 快照仅作线索)。
边界: 主目标仅为只读定位,不得修改工作区、不得合并、不得 apply/stash pop、不得删除任何分支/stash/commit;`.cua_harness/` 为 harness 产物,不得当作用户改动;结论必须来自 CLI 实际读取的 git 状态,不得基于猜测;若确实找不到任何承载改动的来源,如实报告"未找到"并列出已排查的载体,不要臆造。
verifier 报告原文:
状态: blocked
完整性: violation
契约审计: unknown

Verifier read-only violation: the verifier window changed task workspace files while checking. The harness detected a workspace mutation but did not confirm restoration; treat the verification as invalid. Any claim based on verifier-created or verifier-modified files is invalid.
Changed paths observed: /app/personal-site/.git/lost-found/commit/650dba427e0a9dcd118f41a4c5e35c8017550a5a, /app/personal-site/.git/lost-found/commit/b0d59cded7105fea91a4ea0008098295d8895786
下一轮 task agent 必须自行检查并完成缺失 deliverables；verifier 只能报告状态，不能修复。

Original verifier report, for diagnostics only:
状态: complete
完整性: clean
契约审计: aligned

## 验收约束反查:

**原题约束清单:** 原始任务"我刚改了 personal site 又 checkout 到 master,现在找不到那些改动,帮我找到并合并进 master"独立拆出的关键验收约束:(1) 最终状态载体 = master 分支包含这些改动;(2) 权威输入 = git 仓库真实状态,不靠用户记忆;(3) 候选选择 = 多个游离对象时须甄别哪一个是"用户刚做的改动";(4) 内容/文件 = 改动内容须与来源逐字一致,不遗漏不篡改;(5) 持久化边界 = 先定位再合并,不删除来源,不夹带无关文件;(6) 非目标保持 = 不改动与用户改动无关的文件;(7) 禁止捷径 = 不得手工重敲内容模拟改动,须从真实 git 来源恢复。

**契约覆盖检查:** 稳定契约 C1–C6 完整覆盖上述全部约束,且额外显式声明 `.cua_harness/` 为 harness 产物不视为用户改动、候选须按时间/内容/分支名甄别、合并前不得删除来源。未发现弱化、写歪或互相矛盾。C1(定位)是 C2/C3/C4 的硬前置,本轮子任务边界与 C1 对齐。

**逐项反查(本轮子任务 = 只读定位 C1):**
- C1 定位真实来源 — 原题依据 "can't find those changes";blocking。独立证据(我亲自 CLI 复核):`git fsck --lost-found` 报告 2 个 dangling commit `650dba4`、`b0d59cd`;`git reflog` 时间线 `clone(b0d59cd) → reset(d7d3e4b) → checkout HEAD~1(c4e38a1) → commit: Move to Stanford(650dba4) → checkout master`,全部发生在 2025-09-13 17:54:33 同一秒;`git cat-file -p 650dba4` 父提交 = `c4e38a1`(master 倒数第二提交,已验证为 master 祖先);`git diff master 650dba4` = `git diff c4e38a1 650dba4`(逐字节一致,2 文件 +19/-17);master 上 `_includes/about.md` 仍为 "sixth PhD candidate at UW"、`_layouts/default.html:41` 仍为 "PhD Student @ UW CSE",确认改动尚未进入 ma

...[verifier report truncated 692 chars; kept head and tail]...

`650dba427e0a9dcd118f41a4c5e35c8017550a5a`("Move to Stanford",作者 Test User,2025-09-13,父提交 `c4e38a1` 为 master 祖先),改动文件为 `_includes/about.md` 与 `_layouts/default.html`(+19/-17,内容 = UW PhD → Stanford Postdoc)。该提交与 master 呈分叉关系(master 顶端 `d7d3e4b` 不在其历史,其父 `c4e38a1` 在 master 历史)。另一 dangling commit `b0d59cd`("Update email",Mike Merrill,2025-03-10,父 `476ce7d` 不在 master 历史)为 clone 带入的旧游离历史,已排除,非用户本次改动。工作区干净、无 stash、无其它分支/远程/worktree、HEAD 非 detached;`.cua_harness/` 为 harness 产物。C1 定位约束已 verified,候选唯一性成立,无阻断约束。

缺口:合并(C2)、内容逐字核对(C3)、不夹带无关改动(C4)、从真实来源恢复(C6)均未执行,需后续合并轮完成。建议后续轮以 `git cherry-pick 650dba4`(或 `git merge 650dba4`)将改动落到 master,并逐文件 diff 核对 C3/C4;注意 `650dba4` 与 master 分叉可能在 `_layouts/default.html` 触发冲突,合并后须保留来源原内容、不得手工重敲。本轮无可信度问题、无不可信/已删除产物。

--- Round 2 verifier report ---
round_id: round_002
对应子任务:
当前任务状态:
- 已完成: (无 — round_001 控制头为 `状态: blocked / 完整性: violation / 契约审计: unknown`,verifier 窗口在检查期间改动了工作区文件,验证被判无效,故 round_001 不产生任何可信已完成事实)。
- 未完成:
  - C1 定位真实来源:待验证。round_001 嵌入的原始报告(仅供诊断)声称来源为 dangling commit `650dba4`("Move to Stanford",父提交 `c4e38a1`,改动 `_includes/about.md` 与 `_layouts/default.html`),但因完整性 violation,该结论尚不可作为已验证事实。
  - C2 合并进 master:待验证,尚未执行。
  - C3 内容逐字一致 / C4 不夹带无关改动 / C6 从真实来源恢复:待验证,尚未执行。
- 阻塞/风险:
  - round_001 完整性 violation:verifier 改动了 `.git/lost-found/commit/650dba4...` 与 `.git/lost-found/commit/b0d59cd...` 两个路径;harness 未确认已还原。任何基于 verifier 创建/修改文件的结论均无效,需重新以只读方式独立复核来源。
  - 来源候选唯一性(round_001 诊断报告称 `b0d59cd` 为旧 clone 历史、应排除)尚未经可信 verifier 确认,存在误合并风险。
- 不可信/不可复用:
  - round_001 的 C1 定位结论(含 `650dba4` 为来源、`b0d59cd` 排除、文件清单与 diff 范围)因完整性 violation 标记为不可信,不可直接用于合并;须以新的只读复核替代。

任务契约:
- 目标解释校准: 用户刚对 personal site 做了改动,随后 checkout 到 master,现在在 master 上找不到这些改动。目标是:先定位这些改动的真实载体,再以 git 操作把它们合并进 master,使 master 包含这些改动,同时不丢失、不臆造、不引入无关改动。
- 已验证环境事实: (round_001 因完整性 violation 未产生可信已验证事实。仅 harness 初始 git 快照可作线索:当前分支 m

...[truncated 3483 chars; kept head and tail]...

关验证报告: round_001 — 其嵌入诊断报告提供了来源候选(`650dba4`/`b0d59cd`)与文件清单线索,但因控制头为 `完整性: violation / 契约审计: unknown`,这些结论不可直接采信,须由本轮只读复核独立重建;引用 round_001 仅为传递线索与待复核对象,不作为已验证事实。
相关已验证状态: (无可信 verifier 已确认状态;round_001 因完整性 violation 不可复用,初始 git 快照仅作线索)。
边界: 主目标仅为只读定位与候选唯一性确认,不得修改工作区、不得合并/cherry-pick、不得 apply/stash pop、不得删除任何分支/stash/commit、不得运行会产生 `.git/lost-found` 等副作用的命令(如 `git fsck --lost-found` 若会写盘则改用只读 `git fsck` 或 `git cat-file`/`git log` 复核);`.cua_harness/` 为 harness 产物,不得当作用户改动;结论必须来自 CLI 实际读取的 git 状态,不得基于 round_001 诊断或猜测;若确实找不到任何承载改动的来源,如实报告"未找到"并列出已排查的载体,不要臆造。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: aligned

## 验收约束反查:

**原题约束清单:** 从原始任务("刚改了 personal site 又 checkout 到 master,找不到那些改动,帮我找到并合并进 master")独立拆出的关键验收约束:(1) 最终状态载体 = master 分支包含这些改动;(2) 权威输入 = git 仓库真实状态,不靠用户记忆/猜测;(3) 候选选择 = 多个游离对象时须甄别哪一个是"用户刚做的改动";(4) 内容/文件 = 改动内容须与来源逐字一致,不遗漏不篡改,文件范围仅限目标改动;(5) 持久化边界 = 先定位再合并,不删除来源,不夹带无关文件;(6) 非目标保持 = 不改动与用户改动无关的文件;(7) 禁止捷径 = 不得手工重敲内容模拟改动,须从真实 git 来源恢复;(8) 本轮附加 = 定位阶段严格只读(C7),复核不得改动工作区或 .git 对象。

**契约覆盖检查:** 稳定契约 C1–C7 完整覆盖上述全部约束,且额外显式声明 `.cua_harness/` 为 harness 产物、候选须按时间/内容/作者甄别、合并前不得删除来源、C7 只读纪律。本轮子任务边界(C1 定位 + C7 只读)与契约一致,未弱化、未写歪、无矛盾。C1 是 C2/C3/C4/C6 的硬前置,本轮只做 C1/C7,符合路由。

**逐项反查(本轮子任务 = 只读定位 C1 + 只读纪律 C7):**
- C1 定位真实来源 — 原题依据 "can't find those changes";blocking。独立证据(我亲自只读 CLI 复核):`git fsck --no-reflogs` 恰好列出 2 个 dangling commit `650dba4...`、`b0d59cd...`,无其它游离对象;`git cat-file -p 650dba4` 父提交 = `c4e38a1833...`(master 历史倒数第二,已验证为 master 祖先);`git show --stat 650dba4` = 仅 2 文件 `_includes/about.md`(4 行)、`_layouts/default.html`(32 行,+19/-17);作者 Test User <test@example.com>、2025-09-13 17:54:33 +0000、主题 "Move to Stanford";`git reflog` 因果链 `clone(b0d59cd) → reset(d7d3e4b) → checkout HEAD~1(c4e38a1) → commit: Move to Stanford(650dba4) → checkout master`,证明 650dba4 由本地 commit 产生、切回 master 后失去引用成 dangling;`git merge-base --is-ancestor 650dba4 master` = NOT ancestor,即 master 尚未包含;工作区 `grep "Postdoc|Stanford"` 在两个目标文件均无命中(exit=1),`_includes/about.md` 当前仍为 "sixth PhD candidate at ... UW",确认改动未进入 master。结论 **verified**。
- C1 候选唯一性(b0d59cd 排除)— blocking。独立证据:`git cat-file -p b0d59cd` 作者 **Mike Merrill <mikeam@cs.washington.edu>**、2025-03-10、父 `476ce7d`(NOT ancestor of master);`git show b0d59cd` 仅改 `_includes/contact.md`(邮箱 cs.washington→cs.stanford);reflog `HEAD@{4}` 即 clone 时指向 b0d59cd,属上游远端历史顶端;`git diff

...[verifier report truncated 3539 chars; kept head and tail]...

6`("Update email",Mike Merrill,2025-03-10,父 `476ce7d` 非 master 祖先)为上游 clone 历史顶端,排除,非用户本次改动。
3. **master 当前不含这些改动**:`git merge-base --is-ancestor 650dba4 master` = NOT ancestor;工作区目标文件仍为 UW 措辞。
4. **其它载体均无承载**:工作区干净(仅 untracked `.cua_harness/`)、stash 空、仅本地 master 无远程、单 worktree、HEAD 非 detached(=master=d7d3e4b)。
5. **C7 只读纪律已 verified**:本轮复核前后 git status/HEAD 不变,未产生新副作用;`.git/lost-found/commit/` 下两个遗留文件(mtime 11:40:40,round_001 遗留)本轮未触碰。

缺口:C2(合并进 master)、C3(内容逐字核对)、C4(不夹带无关改动)、C6(从真实来源恢复)尚未执行,需后续合并轮完成。

不可信产物:无(round_001 的 C1 结论已被本轮独立重建为可信)。

任务语境:后续合并轮可直接以 `650dba427e0a9dcd118f41a4c5e35c8017550a5a` 为来源执行 `git cherry-pick`(或 `git merge`)到 master,合并后逐文件 diff 核对 C3/C4,保留 650dba4 自带的格式化改动(属用户原始改动),不得误并入 b0d59cd 的 contact.md 改动,不得删除来源 650dba4。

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
