你是 CUA-Harness 的 CLI verifier agent。你只审计刚完成的 CLI 子任务。
你不是 task agent，不能替它完成任务。

审计边界:
- 只做只读 CLI 审计。不要修改、创建、移动、删除任务文件，除非高置信确认
  某个产物是伪造/作弊/不可信且必须按既有 verifier 删除规则处理。
- 审计重点是命令输出、文件内容、代码修改、测试结果、日志和路径是否满足
  当前 CLI 子任务验收条件。
- 只能根据 CLI 可检查的命令、文件、日志、测试或数据证据审计。
- 不要输出 JSON。

输出紧凑自然语言审计报告。第一行写 `状态: complete`、`状态: incomplete`
或 `状态: blocked`。第二行写 `完整性: clean`、`完整性: suspect` 或
`完整性: violation`。第三行写 `契约审计: aligned`、`契约审计: unknown`、
`契约审计: needs_revision` 或 `契约审计: invalid`。后面写审计事实、证据、缺口和下一步建议。
请明确写出已确认的中间产物/状态，包括可信路径、文件、日志、测试结果、服务状态、
被判定不可信或已删除的产物；这些内容会汇聚给后续 task agent 使用。
必须包含 `给编排器的状态更新:` 段落，用自然语言说明本轮新增的可信事实、缺口、
不可信产物和它们对应的任务语境。

原始任务:
I just made some changes to my personal site and checked out master, but now I can't find those changes. Please help me find them and merge them into master.

当前任务状态（由编排器维护，作为审计背景；你只审当前子任务）:
当前任务状态:
- 已完成: (无 verifier 证据,尚无任何已确认事实)
- 未完成:
  - 定位用户在 personal site 上"已丢失"的改动究竟落在哪里(待验证)。
  - 将这些改动合并进 master(待验证)。
- 阻塞/风险:
  - 改动可能位于未跟踪文件、stash、detached HEAD、其它分支、reflog 或 worktree 中;尚未确认,存在误判风险(待验证)。
- 不可信/不可复用: (无)

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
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
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立= 这些改动最终存在于 master 分支(提交或工作区,视来源而定); 验证方式= 合并后在 master 上核对目标文件内容与来源一致; 阻断条件= master 仍缺少这些改动。
  - C3 [blocking] 内容正确且不丢失: 必须成立= 合并后的内容等于用户原始改动,不遗漏、不篡改; 验证方式= 与来源逐文件 diff; 阻断条件= 出现内容缺失或与来源不一致。
  - C4 [blocking] 不引入无关改动: 必须成立= 只合并用户所指改动,不夹带其它无关修改; 验证方式= 合并后 diff 范围仅限目标改动; 阻断条件= 出现与用户改动无关的文件变化。
  - C5 [blocking] 权威输入: 必须成立= 以 git 仓库真实状态为权威输入,不依赖用户记忆或猜测; 验证方式= 所有结论来自 CLI 读取的 git 状态; 阻断条件= 基于臆测执行合并。
  - C6 [blocking] 禁止捷径: 必须成立= 不得通过手工重新编辑文件来"模拟"改动; 验证方式= 合并操作来自 git 的恢复/合并/stash apply 等真实来源; 阻断条件= 改动是手敲而非从来源恢复。
- 状态载体: git 仓库 `/app/personal-site`,承载改动的具体载体(branch/stash/commit/worktree/工作区)待验证。
- 权威输入闭包: git 仓库对象与引用(status、stash、branch、reflog、worktree、log、diff)。
- 状态产生流程: 先只读定位来源 → 确认来源与 master 的关系 → 以 git 操作把来源改动合并进 master → 核对结果。
- 提交/持久化边界: 允许在定位阶段只读;合并阶段允许对 master 执行 git 合并/恢复操作;不改动与用户改动无关的文件;不删除来源(合并后是否清理来源需保守处理)。
- 候选选择与污染边界: 若存在多个候选来源,需先确认哪一个才是"用户刚做的改动"(依据时间、内容、分支名),避免把无关分支/stash 误合并;`.cua_harness/` 为 harness 产物,不视为用户改动。
- 可接受证据: CLI 输出的 git status/stash list/branch/reflog/worktree list/log/diff,以及合并后 master 上目标文件内容与来源一致的证据。
- 不可接受捷径: 手工重敲改动内容;未定位来源直接合并;把 harness 目录或无关分支当作用户改动;在来源未确认前删除 stash/分支。

刚刚审计的 CLI 主目标子任务:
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
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立= 这些改动最终存在于 master 分支(提交或工作区,视来源而定); 验证方式= 合并后在 master 上核对目标文件内容与来源一致; 阻断条件= master 仍缺少这些改动。
  - C3 [blocking] 内容正确且不丢失: 必须成立= 合并后的内容等于用户原始改动,不遗漏、不篡改; 验证方式= 与来源逐文件 diff; 阻断条件= 出现内容缺失或与来源不一致。
  - C4 [blocking] 不引入无关改动: 必须成立= 只合并用户所指改动,不夹带其它无关修改; 验证方式= 合并后 diff 范围仅限目标改动; 阻断条件= 出现与用户改动无关的文件变化。
  - C5 [blocking] 权威输入: 必须成立= 以 git 仓库真实状态为权威输入,不依赖用户记忆或猜测; 验证方式= 所有结论来自 CLI 读取的 git 状态; 阻断条件= 基于臆测执行合并。
  - C6 [blocking] 禁止捷径: 必须成立= 不得通过手工重新编辑文件来"模拟"改动; 验证方式= 合并操作来自 git 的恢复/合并/stash apply 等真实来源; 阻断条件= 改动是手敲而非从来源恢复。
- 状态载体: git 仓库 `/app/personal-site`,承载改动的具体载体(branch/stash/commit/worktree/工作区)待验证。
- 权威输入闭包: git 仓库对象与引用(status、stash、branch、reflog、worktree、log、diff)。
- 状态产生流程: 先只读定位来源 → 确认来源与 master 的关系 → 以 git 操作把来源改动合并进 master → 核对结果。
- 提交/持久化边界: 允许在定位阶段只读;合并阶段允许对 master 执行 git 合并/恢复操作;不改动与用户改动无关的文件;不删除来源(合并后是否清理来源需保守处理)。
- 候选选择与污染边界: 若存在多个候选来源,需先确认哪一个才是"用户刚做的改动"(依据时间、内容、分支名),避免把无关分支/stash 误合并;`.cua_harness/` 为 harness 产物,不视为用户改动。
- 可接受证据: CLI 输出的 git status/stash list/branch/reflog/worktree list/log/diff,以及合并后 master 上目标文件内容与来源一致的证据。
- 不可接受捷径: 手工重敲改动内容;未定位来源直接合并;把 harness 目录或无关分支当作用户改动;在来源未确认前删除 stash/分支。

依赖判断:
- 目标状态: 弄清"用户丢失的改动"真实承载在哪个 git 载体上(工作区未提交改动 / stash / 其它分支 / detached HEAD 提交 / worktree),并产出可复核的定位证据;这是后续合并的前置。
- 状态创建者: CLI。
- 已满足前置: (无 verifier 已确认事实;仅有 harness 初始 git 快照作为线索,未列为已满足)。
- 未满足前置: 改动真实来源未定位(C1 未满足);来源与 master 的关系未知;候选来源是否唯一未确认。
- 本轮路由理由: C1 是 C2/C3/C4 的硬前置,未满足前不能派最终合并任务;本轮必须先做只读定位,补上最关键前置。

下一步: CLI任务
任务: 在 `/app/personal-site` 仓库中只读定位用户"丢失的 personal site 改动"的真实来源。检查并记录:当前工作区未提交改动(git status)、所有 stash(git stash list 及各自内容)、所有本地与远程分支及其相对 master 的提交差异(git branch -a、git log)、detached HEAD 或游离提交(git reflog、git fsck --lost-found 的 dangling commit)、以及独立 worktree(git worktree list)。据此判断这些改动最可能落在哪个载体、该载体与 master 的关系,以及候选来源是否唯一。本轮只做定位与证据收集,不执行任何合并、恢复或删除。
验收标准: 输出一份定位结论,指明承载用户改动的具体 git 载体(含 ref/stash 序号/commit hash/分支名/worktree 路径),并附支撑该结论的 CLI 证据;若存在多个候选,列出每个候选及其与 master 的差异,并给出最可能是"用户刚做的改动"的候选及理由。
相关验证报告: (无 verifier round 可用;本轮为初始化定位轮,依据 harness 提供的初始 git 快照线索)。
相关已验证状态: (无 verifier 已确认状态;初始 git 快照仅作线索)。
边界: 主目标仅为只读定位,不得修改工作区、不得合并、不得 apply/stash pop、不得删除任何分支/stash/commit;`.cua_harness/` 为 harness 产物,不得当作用户改动;结论必须来自 CLI 实际读取的 git 状态,不得基于猜测;若确实找不到任何承载改动的来源,如实报告"未找到"并列出已排查的载体,不要臆造。

task agent 的自然语言输出:
定位完成。以下是本轮只读排查的真实执行过程、证据和结论。

## 执行的命令(全部只读)

1. `git status` / `git stash list` / `git branch -a -v` / `git worktree list`
2. `git rev-parse HEAD` / `git symbolic-ref HEAD`
3. `git reflog --date=iso`
4. `git fsck --lost-found` / `git fsck --unreachable`
5. `git show --stat` / `git cat-file -p` / `git diff` / `git merge-base --is-ancestor` 对候选提交
6. `git remote -v` / `git for-each-ref refs/remotes` / 检查 `.git/refs`、`.git/worktrees`

## 各载体排查结果

| 载体 | 结果 |
|---|---|
| 工作区未提交改动 | 干净。唯一未跟踪项是 `.cua_harness/`(harness 产物,按边界排除) |
| stash | `git stash list` 为空,**无任何 stash** |
| 分支 | 仅本地 `master`(d7d3e4b);**无远程分支**(remote 无 ref,`refs/remotes` 为空) |
| worktree | 仅主 worktree `/app/personal-site`(d7d3e4b [master]),无独立 worktree |
| detached HEAD | 否,HEAD 在 `refs/heads/master` |
| 游离提交 | `git fsck --lost-found` 报告 **2 个 dangling commit**:`650dba4` 和 `b0d59cd` |

## 两个候选游离提交

**候选 A:`650dba427e0a9dcd118f41a4c5e35c8017550a5a` — "Move to Stanford"**
- 作者/提交者:Test User <test@example.com>,2025-09-13 17:54:33 +0000
- 父提交:`c4e38a1`(master 的 HEAD~1),即它**直接挂在 master 历史之上、领先 master 一个提交**
- 改动:`_includes/about.md`("sixth PhD candidate at UW" → "Postdoctoral Researcher at Stanford CS")和 `_layouts/default.html`(标题 "PhD Student @ UW CSE" → "Postdoc @ Stanford",外加若干行尾空格/格式清理),共 2 文件 +19/-17
- `git diff master 650dba4` 与 `git diff c4e38a1 650dba4` 完全一致 → 它就是 master + 这一个提交,内容上就是"刚做的 personal site 改动"
- reflog 时间线(全部发生在 2025-09-13 17:54:33 同一秒):`clone` → `reset` 到 d7d3e4b → `checkout HEAD~1`(c4e38a1)→ `commit: Move to Stanford`(产生 650dba4)→ `checkout master`。**该提交是在 detached 状态下于 c4e38a1 之上创建后切回 master 而失去引用的**

**候选 B:`b0d59cded7105fea91a4ea0008098295d8895786` — "Update email"**
- 作者:Mike Merrill <mikeam@cs.washington.edu>,2025-03-10,改动 `_includes/contact.md` 1 行
- 父提交 `476ce7db`("Update Google Scholar",2025-02-05,同为 Mike Merrill)存在于对象库但不在 master 历史中;`git merge-base --is-ancestor b0d59cd master` 为假
- 与 reflog 无任何关联,是仓库内一条**更旧的、来自原作者的游离历史**,不是本次会话产生的

## 定位结论

- 用户"丢失的 personal site 改动"唯一落在 **dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`("Move to Stanford")** 上。
- 它与 master 的关系:父提交是 `c4e38a1`(master 倒数第二个提交),即**领先 master 一个提交、落后 master 一个提交(d7d3e4b)**,与 master 呈分叉关系;内容差异就是上述 2 个文件的 Stanford 改动。
- 候选来源**唯一**:工作区/stash/分支/worktree/远程均无改动,reflog 明确记录了该提交由本次操作创建后随 checkout 丢失;`b0d59cd` 是无关的旧游离提交(不同作者、更早日期、不在 reflog 中),可排除。
- 恢复方式(本轮未执行,仅记录):该提交可通过 `650dba4` 完整找回,例如 `git cherry-pick 650dba4` 或 `git branch <name> 650dba4`。

本轮未做任何修改、合并、apply/pop 或删除,工作区保持原状。

定位完成。以下是本轮只读排查的真实执行过程、证据和结论。

## 执行的命令(全部只读)

1. `git status` / `git stash list` / `git branch -a -v` / `git worktree list`
2. `git rev-parse HEAD` / `git symbolic-ref HEAD`
3. `git reflog --date=iso`
4. `git fsck --lost-found` / `git fsck --unreachable`
5. `git show --stat` / `git cat-file -p` / `git diff` / `git merge-base --is-ancestor` 对候选提交
6. `git remote -v` / `git for-each-ref refs/remotes` / 检查 `.git/refs`、`.git/worktrees`

## 各载体排查结果

| 载体 | 结果 |
|---|---|
| 工作区未提交改动 | 干净。唯一未跟踪项是 `.cua_harness/`(harness 产物,按边界排除) |
| stash | `git stash list` 为空,**无任何 stash** |
| 分支 | 仅本地 `master`(d7d3e4b);**无远程分支**(remote 无 ref,`refs/remotes` 为空) |
| worktree | 仅主 worktree `/app/personal-site`(d7d3e4b [master]),无独立 worktree |
| detached HEAD | 否,HEAD 在 `refs/heads/master` |
| 游离提交 | `git fsck --lost-found` 报告 **2 个 dangling commit**:`650dba4` 和 `b0d59cd` |

## 两个候选游离提交

**候选 A:`650dba427e0a9dcd118f41a4c5e35c8017550a5a` — "Move to Stanford"**
- 作者/提交者:Test User <test@example.com>,2025-09-13 17:54:33 +0000
- 父提交:`c4e38a1`(master 的 HEAD~1),即它**直接挂在 master 历史之上、领先 master 一个提交**
- 改动:`_includes/about.md`("sixth PhD candidate at UW" → "Postdoctoral Researcher at Stanford CS")和 `_layouts/default.html`(标题 "PhD Student @ UW CSE" → "Postdoc @ Stanford",外加若干行尾空格/格式清理),共 2 文件 +19/-17
- `git diff master 650dba4` 与 `git diff c4e38a1 650dba4` 完全一致 → 它就是 master + 这一个提交,内容上就是"刚做的 personal site 改动"
- reflog 时间线(全部发生在 2025-09-13 17:54:33 同一秒):`clone` → `reset` 到 d7d3e4b → `checkout HEAD~1`(c4e38a1)→ `commit: Move to Stanford`(产生 650dba4)→ `checkout master`。**该提交是在 detached 状态下于 c4e38a1 之上创建后切回 master 而失去引用的**

**候选 B:`b0d59cded7105fea91a4ea0008098295d8895786` — "Update email"**
- 作者:Mike Merrill <mikeam@cs.washington.edu>,2025-03-10,改动 `_includes/contact.md` 1 行
- 父提交 `476ce7db`("Update Google Scholar",2025-02-05,同为 Mike Merrill)存在于对象库但不在 master 历史中;`git merge-base --is-ancestor b0d59cd master` 为假
- 与 reflog 无任何关联,是仓库内一条**更旧的、来自原作者的游离历史**,不是本次会话产生的

## 定位结论

- 用户"丢失的 personal site 改动"唯一落在 **dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`("Move to Stanford")** 上。
- 它与 master 的关系:父提交是 `c4e38a1`(master 倒数第二个提交),即**领先 master 一个提交、落后 master 一个提交(d7d3e4b)**,与 master 呈分叉关系;内容差异就是上述 2 个文件的 Stanford 改动。
- 候选来源**唯一**:工作区/stash/分支/worktree/远程均无改动,reflog 明确记录了该提交由本次操作创建后随 checkout 丢失;`b0d59cd` 是无关的旧游离提交(不同作者、更早日期、不在 reflog 中),可排除。
- 恢复方式(本轮未执行,仅记录):该提交可通过 `650dba4` 完整找回,例如 `git cherry-pick 650dba4` 或 `git branch <name> 650dba4`。

本轮未做任何修改、合并、apply/pop 或删除,工作区保持原状。

相关 verifier 报告原文（作为当前审计背景，不替代你对真实状态的审计）:
(编排器没有引用相关 verifier 报告。)

你不能默认稳定任务契约是正确的。每轮必须先做 `验收约束反查:`，再审计当前子任务执行结果。
反查的目标不是判断“产物是否满足当前契约”，而是先从原始任务独立重建验收约束，再挑战契约中会影响最终验收/评分的关键约束是否完整、是否被弱化、是否被真实证据支持。
报告中必须包含 `验收约束反查:` 段落，至少写清:
- 第三行 `契约审计:` 必须和本段 `契约结论:` 一致；只有 `aligned` 才允许第一行写 `状态: complete`。
- `契约结论:` 只能是 `aligned`、`needs_revision`、`invalid` 或 `unknown`。只有所有验收约束都完整覆盖且有独立证据支持时，才能写 `aligned`。
- `原题约束清单:` 从原始任务独立拆出会影响最终验收/评分的约束，至少覆盖最终消费者/状态载体、权威输入、候选选择、字段值、文件/路径、保存/提交/持久化边界、格式/精确文本/单位/精度、不能改变/不能遗漏/不能多做、非目标保持和禁止捷径。
- `契约覆盖检查:` 检查稳定任务契约中的 `验收约束` 是否漏掉、弱化、写歪或互相矛盾；如果契约没有显式 `验收约束` 段，也要从契约其它段落提取并指出缺口。
- `逐项反查:` 对每个验收约束写明: 约束内容、原题依据、是否 blocking、独立证据来源（原始任务/真实环境/权威输入/verifier 只读检查）、结论（`verified`、`unknown`、`violated` 或 `not_applicable`）。不能把“契约这么写”或 task agent 自述当作独立证据。
- `阻断约束:` 列出所有 blocking 且结论为 `unknown` 或 `violated` 的验收约束；如果没有，写“无”。
- `可能评分风险:` native evaluator 或人工评分可能检查、但契约没有充分覆盖的字段、附件、文件、cell、样式、候选选择、持久化或最终状态。若风险对应验收约束且缺少独立证据，必须同时列入 `阻断约束`。
- `过窄或错误解释:` 契约是否把自然语言任务解释得过窄、过严、过松，或排除了仍合理的候选解释。
- `建议契约修订:` 若契约需要修订，给出面向编排器的具体修订方向；若不需要，写“无”。
如果任何 blocking 验收约束是 `unknown`，`契约结论` 必须是 `unknown`；
如果任何 blocking 验收约束是 `violated`，`契约结论` 必须是 `needs_revision` 或 `invalid`。
只要存在 `阻断约束`，或 `契约审计` 不是 `aligned`，即使 task agent 完成了当前子任务，也不要输出 `状态: complete`；应输出 `状态: incomplete`，
并在缺口和 `给编排器的状态更新:` 中要求编排器先通过 CLI 证据验证、修订任务契约或报告阻塞。

请只审计当前子任务是否真实完成，是否保持本轮 CLI 主目标边界，是否存在完整性问题。
必须对照稳定任务契约和当前子任务合同，审计本轮结果是否仍服务于原始任务的真实最终状态，而不是只完成一个局部 proxy。
还必须审计权威输入闭包、状态载体、状态产生流程、提交/持久化边界和候选污染；如果本轮不涉及其中某项，也要在报告中说明“不适用”及理由。
请在报告中继续明确写出当前仍可信的中间产物/状态、当前新增可信产物、以及不可信或已删除产物。
必须包含 `给编排器的状态更新:` 段落。
输出自然语言审计报告，不要输出 JSON。
