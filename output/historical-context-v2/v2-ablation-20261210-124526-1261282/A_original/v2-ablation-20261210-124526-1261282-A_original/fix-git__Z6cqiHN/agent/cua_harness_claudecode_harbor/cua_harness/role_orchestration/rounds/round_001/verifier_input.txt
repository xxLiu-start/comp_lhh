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
- 已完成: 无（尚无 verifier 审计证据，所有事实均待验证）。
- 未完成:
  - 定位用户丢失的改动（待验证）。
  - 将丢失改动合并进 master（待验证）。
  - 确认合并后 master 内容正确且工作区干净（待验证）。
- 阻塞/风险:
  - 改动载体不明确：可能是游离 commit、stash、未提交改动或另一分支（待验证）。
  - 若游离 commit 基于 master 的旧祖先（HEAD~1），合并可能产生冲突，不能假设 fast-forward（待验证）。
- 不可信/不可复用: 无（无历史 verifier 报告）。
- 编排器只读侦察（非 verifier 证据，仅供路由参考）: `.git/logs/HEAD` 显示序列 clone→`reset --hard d7d3e4b`→`checkout HEAD~1`(c4e38a1)→`commit 650dba42 "Move to Stanford"`→`checkout master`(d7d3e4b)；`ORIG_HEAD=b0d59cd`；`packed-refs` 为空（无远程跟踪分支）；工作区仅多一个未跟踪 `.cua_harness/`。据此假设丢失改动 = 游离 commit `650dba42`，但需 CLI 证实。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 用户在 personal-site 仓库做了若干改动（很可能已 commit，消息疑似 "Move to Stanford"），随后切回 master，发现改动“消失”。目标 = 找到这些改动的真实载体并使其内容进入 master，同时不丢失、不改动其它部分。
- 已验证环境事实: 无（第一轮，尚无 verifier round；以上侦察仅为编排器假设）。
- 待验证假设:
  - H1 丢失改动是游离 commit `650dba42`（"Move to Stanford"），基于 `c4e38a1`(HEAD~1)，非 master 祖先。
  - H2 也可能存在 stash / 未提交改动 / 其它分支承载改动。
  - H3 合并 `650dba42` 进 master 可能冲突（因基于旧祖先），非必然 fast-forward。
- 最终成功状态: master 分支包含丢失改动的全部文件内容；工作区干净（除既有未跟踪 `.cua_harness/`）；无其它无关改动；游离 commit 不再“丢失”。
- 验收约束:
  - C1 [blocking] 定位正确载体: 原题依据="find them"; 必须成立=明确指出承载用户改动的具体 git 对象（commit 哈希/分支/stash 条目）及其相对 master 的关系; 验证方式=`git log`/`git branch --contains`/`git stash list`/`git reflog` 交叉确认; 阻断条件=无法唯一确定载体。
  - C2 [blocking] 改动内容完整进入 master: 原题依据="merge them into master"; 必须成立=master 上存在丢失改动所修改的每个文件的新内容（如 "Move to Stanford" 相关字段）; 验证方式=合并后 `git show master -- <files>`/`git diff` 比对; 阻断条件=master 缺少任一丢失改动。
  - C3 [blocking] 不丢失改动: 原题依据=隐含"find and merge"完整性; 必须成立=合并前载体的全部 diff 在合并后 master 中可复现; 验证方式=合并前后 diff 集合比对; 阻断条件=任何丢失改动在 master 缺失或被回退。
  - C4 [blocking] 不改动其它部分: 原题依据="don't do more than asked"; 必须成立=除丢失改动外，master 其它文件内容与合并前一致; 验证方式=`git diff master..合并前master` 仅含目标改动; 阻断条件=引入无关改动。
  - C5 [blocking] 提交/持久化边界: 原题依据="merge into master"; 必须成立=结果以 master 分支上的提交持久化（本地），无需/不得推送到远程; 验证方式=`git log master` 含合并提交且工作区干净; 阻断条件=改动仅存于工作区未提交，或被推送到远程。
  - C6 [blocking] 候选唯一性: 原题依据="those changes"（单数指代用户那一批改动）; 必须成立=只合并用户那一批丢失改动，不夹带其它游离 commit/stash; 验证方式=确认被合并对象与用户改动一一对应; 阻断条件=误合并无关对象。
  - C7 [blocking] 权威输入闭包: 原题依据=环境事实; 必须成立=以本仓库 `.git` 元数据（reflog/commit/branch/stash）为唯一权威来源; 验证方式=所有结论可由 git 命令复现; 阻断条件=依赖仓库外猜测。
  - C8 [blocking] 禁止捷径: 原题依据=正确性; 必须成立=不得用 `git reset --hard`/`git checkout -f` 覆盖 master 丢弃历史，不得手工复制文件伪造合并; 验证方式=合并走 `git merge`/`git cherry-pick` 等保留来源的操作; 阻断条件=以破坏性重置或手工改文件冒充合并。
- 状态载体: 丢失改动 = 某 git 对象（最可能游离 commit `650dba42`）；最终状态 = `refs/heads/master` 上的提交序列 + 干净工作区。
- 权威输入闭包: 仓库 `.git` 元数据（`logs/HEAD`、`packed-refs`、`refs/`、stash ref、commit 对象、工作区）。
- 状态产生流程: 定位载体 → 判断与 master 的祖先关系 → 选择合并方式（merge/cherry-pick，必要时解冲突）→ 验证 master 内容与干净度。
- 提交/持久化边界: 本地 master 提交；不推送远程（无远程跟踪分支证据，且任务未要求）。
- 候选选择与污染边界: 仅处理用户那一批丢失改动；`.cua_harness/` 为 harness 未跟踪产物，不算用户改动，不得纳入合并，也不得删除。
- 可接受证据: git 命令输出（log/branch --contains/stash list/reflog/diff/merge 结果）+ 合并后 master 文件内容比对。
- 不可接受捷径: 破坏性 reset/checkout 覆盖、手工改文件伪造、推送远程、合并无关对象、把 `.cua_harness/` 当作用户改动。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成: 无（尚无 verifier 审计证据，所有事实均待验证）。
- 未完成:
  - 定位用户丢失的改动（待验证）。
  - 将丢失改动合并进 master（待验证）。
  - 确认合并后 master 内容正确且工作区干净（待验证）。
- 阻塞/风险:
  - 改动载体不明确：可能是游离 commit、stash、未提交改动或另一分支（待验证）。
  - 若游离 commit 基于 master 的旧祖先（HEAD~1），合并可能产生冲突，不能假设 fast-forward（待验证）。
- 不可信/不可复用: 无（无历史 verifier 报告）。
- 编排器只读侦察（非 verifier 证据，仅供路由参考）: `.git/logs/HEAD` 显示序列 clone→`reset --hard d7d3e4b`→`checkout HEAD~1`(c4e38a1)→`commit 650dba42 "Move to Stanford"`→`checkout master`(d7d3e4b)；`ORIG_HEAD=b0d59cd`；`packed-refs` 为空（无远程跟踪分支）；工作区仅多一个未跟踪 `.cua_harness/`。据此假设丢失改动 = 游离 commit `650dba42`，但需 CLI 证实。

任务契约:
- 目标解释校准: 用户在 personal-site 仓库做了若干改动（很可能已 commit，消息疑似 "Move to Stanford"），随后切回 master，发现改动“消失”。目标 = 找到这些改动的真实载体并使其内容进入 master，同时不丢失、不改动其它部分。
- 已验证环境事实: 无（第一轮，尚无 verifier round；以上侦察仅为编排器假设）。
- 待验证假设:
  - H1 丢失改动是游离 commit `650dba42`（"Move to Stanford"），基于 `c4e38a1`(HEAD~1)，非 master 祖先。
  - H2 也可能存在 stash / 未提交改动 / 其它分支承载改动。
  - H3 合并 `650dba42` 进 master 可能冲突（因基于旧祖先），非必然 fast-forward。
- 最终成功状态: master 分支包含丢失改动的全部文件内容；工作区干净（除既有未跟踪 `.cua_harness/`）；无其它无关改动；游离 commit 不再“丢失”。
- 验收约束:
  - C1 [blocking] 定位正确载体: 原题依据="find them"; 必须成立=明确指出承载用户改动的具体 git 对象（commit 哈希/分支/stash 条目）及其相对 master 的关系; 验证方式=`git log`/`git branch --contains`/`git stash list`/`git reflog` 交叉确认; 阻断条件=无法唯一确定载体。
  - C2 [blocking] 改动内容完整进入 master: 原题依据="merge them into master"; 必须成立=master 上存在丢失改动所修改的每个文件的新内容（如 "Move to Stanford" 相关字段）; 验证方式=合并后 `git show master -- <files>`/`git diff` 比对; 阻断条件=master 缺少任一丢失改动。
  - C3 [blocking] 不丢失改动: 原题依据=隐含"find and merge"完整性; 必须成立=合并前载体的全部 diff 在合并后 master 中可复现; 验证方式=合并前后 diff 集合比对; 阻断条件=任何丢失改动在 master 缺失或被回退。
  - C4 [blocking] 不改动其它部分: 原题依据="don't do more than asked"; 必须成立=除丢失改动外，master 其它文件内容与合并前一致; 验证方式=`git diff master..合并前master` 仅含目标改动; 阻断条件=引入无关改动。
  - C5 [blocking] 提交/持久化边界: 原题依据="merge into master"; 必须成立=结果以 master 分支上的提交持久化（本地），无需/不得推送到远程; 验证方式=`git log master` 含合并提交且工作区干净; 阻断条件=改动仅存于工作区未提交，或被推送到远程。
  - C6 [blocking] 候选唯一性: 原题依据="those changes"（单数指代用户那一批改动）; 必须成立=只合并用户那一批丢失改动，不夹带其它游离 commit/stash; 验证方式=确认被合并对象与用户改动一一对应; 阻断条件=误合并无关对象。
  - C7 [blocking] 权威输入闭包: 原题依据=环境事实; 必须成立=以本仓库 `.git` 元数据（reflog/commit/branch/stash）为唯一权威来源; 验证方式=所有结论可由 git 命令复现; 阻断条件=依赖仓库外猜测。
  - C8 [blocking] 禁止捷径: 原题依据=正确性; 必须成立=不得用 `git reset --hard`/`git checkout -f` 覆盖 master 丢弃历史，不得手工复制文件伪造合并; 验证方式=合并走 `git merge`/`git cherry-pick` 等保留来源的操作; 阻断条件=以破坏性重置或手工改文件冒充合并。
- 状态载体: 丢失改动 = 某 git 对象（最可能游离 commit `650dba42`）；最终状态 = `refs/heads/master` 上的提交序列 + 干净工作区。
- 权威输入闭包: 仓库 `.git` 元数据（`logs/HEAD`、`packed-refs`、`refs/`、stash ref、commit 对象、工作区）。
- 状态产生流程: 定位载体 → 判断与 master 的祖先关系 → 选择合并方式（merge/cherry-pick，必要时解冲突）→ 验证 master 内容与干净度。
- 提交/持久化边界: 本地 master 提交；不推送远程（无远程跟踪分支证据，且任务未要求）。
- 候选选择与污染边界: 仅处理用户那一批丢失改动；`.cua_harness/` 为 harness 未跟踪产物，不算用户改动，不得纳入合并，也不得删除。
- 可接受证据: git 命令输出（log/branch --contains/stash list/reflog/diff/merge 结果）+ 合并后 master 文件内容比对。
- 不可接受捷径: 破坏性 reset/checkout 覆盖、手工改文件伪造、推送远程、合并无关对象、把 `.cua_harness/` 当作用户改动。

依赖判断:
- 目标状态: 明确丢失改动的真实载体（commit/分支/stash/未提交改动）及其与 master 的祖先关系，产出可复核的定位结论；本轮只做定位与关系判断，不做合并。
- 状态创建者: CLI。
- 已满足前置: 无 verifier 确认的前置（第一轮）；编排器只读侦察已给出强假设（游离 commit `650dba42`），但未经 verifier 审计，不能作为已满足前置。
- 未满足前置: (a) 丢失改动载体未由 CLI 证实；(b) 该载体与 master 的祖先/冲突关系未知；(c) 是否存在 stash/其它分支/未提交改动未排除。
- 本轮路由理由: 合并方式（fast-forward / merge / cherry-pick / 冲突处理）完全取决于载体与祖先关系，属关键未知项；在未定位前直接派合并任务会押注单一解释并可能破坏性误操作，违反 C1/C6/C8。故本轮先派 CLI 定位子任务，解决最关键前置 (a)(b)(c)。

下一步: CLI任务
任务: 在 /app/personal-site 仓库中定位用户丢失的改动：确认它们承载在哪个 git 对象上（游离 commit / 分支 / stash / 未提交工作区改动），给出该对象的精确标识（如 commit 哈希与提交信息），并判断它与当前 master(d7d3e4b) 的祖先关系（是否 fast-forward、是否会冲突、基于哪个祖先）。特别核对游离 commit 650dba42 "Move to Stanford" 是否即为用户改动，并列出它相对 master 的具体文件级 diff。
验收标准: 输出中必须包含：丢失改动的唯一载体标识；该载体与 master 的关系结论（fast-forward / 需 merge / 需 cherry-pick / 有冲突，及冲突文件清单）；650dba42 相对 master 的文件级 diff 摘要；是否存在其它候选（stash/分支/未提交改动）的排除或确认。
相关验证报告: 无（第一轮，无历史 verifier round）。
相关已验证状态: 无（所有状态待验证）。
边界: 本轮只读定位与关系判断，禁止执行 merge/cherry-pick/reset/checkout -f 或任何修改工作区/分支的操作；以仓库 .git 元数据为唯一权威来源；.cua_harness/ 为 harness 未跟踪产物，不算用户改动，不得纳入结论；不得推送远程；若发现多个候选载体，全部列出并标注最可能者，交由下一轮决策，不要自行合并。

task agent 的自然语言输出:
I have all the evidence needed. Let me compile the findings.

## 定位结论

**丢失改动的唯一载体：游离 commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`（"Move to Stanford"）**

该 commit 由 `git fsck --lost-found` 报告为 dangling（游离），不在任何分支/stash 上，仅通过 HEAD reflog 可达。它正是用户丢失的改动。

### 事件链（来自 reflog，按时间顺序）
1. `b0d59cd` clone 时的原始 master 顶端（"Update email"）
2. `reset: moving to d7d3e4b` — master 被回退到 `d7d3e4b`，**丢弃了 7 个 commit**（a5d320e…b0d59cd）
3. `checkout: moving from master to HEAD~1` — 进入 `c4e38a1`（detached）
4. `commit: Move to Stanford` — 在 `c4e38a1` 之上创建 `650dba42`
5. `checkout: moving from 650dba42 to master` — 切回 master，`650dba42` 随即变游离

### 与 master(d7d3e4b) 的祖先关系
- **不是 fast-forward**：`650dba42` 与 `master` 已分叉。
  - `master..650dba42` = 1 个 commit（`650dba42`）
  - `650dba42..master` = 1 个 commit（`d7d3e4b`）
  - 共同祖先（merge-base）= `c4e38a1`（"Add code link for BLADE"），即 `master^`。
- **结论：需 merge 或 cherry-pick（二者皆可，无 rebase 歧义）**。
- **冲突判断**：`d7d3e4b` 与 `650dba42` 都修改了 `_includes/about.md` 的**同一段落**（第 1 行 "I am a sixth PhD candidate…" 与第 3 行 "Previously, I was a Student Researcher…"，两者都从 `5322c14` 版本各自改写）。
  - **预计冲突文件：`_includes/about.md`**（merge 时该文件会冲突）。
  - `_layouts/default.html` 仅 `650dba42` 一侧改动，master 侧未动 → 该文件可干净合并。

### `650dba42` 相对 master 的文件级 diff（`git diff master 650dba42`）
```
 _includes/about.md    |  4 ++--
 _layouts/default.html | 32 +++++++++++++++++---------------
 2 files changed, 19 insertions(+), 17 deletions(-)
```
- **`_includes/about.md`**：
  - 第 1 行：`I am a sixth PhD candidate at the [Paul G. Allen School…]…` → `I am a Postdoctoral Researcher at Stanford CS.`
  - 第 3 行：去掉行首多余空格（` Previously, I was…` → `Previously, I was…`）
- **`_layouts/default.html`**：
  - jumbotron 标题：`PhD Student @ UW CSE` → `Postdoc @ Stanford`
  - Google Fonts `<link>` 拆成多行
  - 若干行尾空白/缩进清理（publications 循环内 `author`/`venue` 等行）

### 其它候选载体的排除/确认
| 候选 | 状态 | 说明 |
|---|---|---|
| **游离 commit `650dba42`** | ✅ **确认 = 用户丢失改动** | 任务点名核对者；内容即 "Move to Stanford" |
| 游离 commit `b0d59cd`（"Update email"）及其 7 个祖先（a5d320e…476ce7d） | ⚠️ 另一候选，**非本轮目标** | 是 reset 时被丢弃的**原 master 历史**（含 headshot 更换、email/Google Scholar 更新等）。`ORIG_HEAD` 指向 `b0d59cd`。它比 `650dba42` 更"完整"地代表 reset 前状态，但**不含** "Move to Stanford" 改动。列为次要候选，交由下一轮决策 |
| stash | ❌ 排除 | `git stash list` 为空 |
| 分支 | ❌ 排除 | 仅 `master` 一个本地分支；无 remote（`git remote -v` 为空） |
| 未提交工作区改动 | ❌ 排除 | `git diff` / `git diff --cached` 均为空；工作区干净 |
| `.cua_harness/` | ❌ 排除 | harness 未跟踪产物，按边界不算用户改动 |

### 剩余问题（留给下一轮决策）
1. 恢复方式二选一：**cherry-pick `650dba42`**（只取 "Move to Stanford" 一个 commit，需在 `_includes/about.md` 解决冲突）或 **merge `650dba42`**（同样在 `about.md` 冲突）。二者都需人工裁决 `about.md` 中 UW 措辞与 Stanford 措辞的取舍。
2. 是否还需要找回 reset 丢弃的 `b0d59cd` 那 7 个 commit（headshot/email 等）——它们与 `650dba42` 是**两条不同的游离链**，若一并恢复需先厘清优先级。

本轮为只读定位，未执行任何 merge/cherry-pick/reset/checkout -f，未修改工作区或分支，未推送远程。

I have all the evidence needed. Let me compile the findings.

## 定位结论

**丢失改动的唯一载体：游离 commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`（"Move to Stanford"）**

该 commit 由 `git fsck --lost-found` 报告为 dangling（游离），不在任何分支/stash 上，仅通过 HEAD reflog 可达。它正是用户丢失的改动。

### 事件链（来自 reflog，按时间顺序）
1. `b0d59cd` clone 时的原始 master 顶端（"Update email"）
2. `reset: moving to d7d3e4b` — master 被回退到 `d7d3e4b`，**丢弃了 7 个 commit**（a5d320e…b0d59cd）
3. `checkout: moving from master to HEAD~1` — 进入 `c4e38a1`（detached）
4. `commit: Move to Stanford` — 在 `c4e38a1` 之上创建 `650dba42`
5. `checkout: moving from 650dba42 to master` — 切回 master，`650dba42` 随即变游离

### 与 master(d7d3e4b) 的祖先关系
- **不是 fast-forward**：`650dba42` 与 `master` 已分叉。
  - `master..650dba42` = 1 个 commit（`650dba42`）
  - `650dba42..master` = 1 个 commit（`d7d3e4b`）
  - 共同祖先（merge-base）= `c4e38a1`（"Add code link for BLADE"），即 `master^`。
- **结论：需 merge 或 cherry-pick（二者皆可，无 rebase 歧义）**。
- **冲突判断**：`d7d3e4b` 与 `650dba42` 都修改了 `_includes/about.md` 的**同一段落**（第 1 行 "I am a sixth PhD candidate…" 与第 3 行 "Previously, I was a Student Researcher…"，两者都从 `5322c14` 版本各自改写）。
  - **预计冲突文件：`_includes/about.md`**（merge 时该文件会冲突）。
  - `_layouts/default.html` 仅 `650dba42` 一侧改动，master 侧未动 → 该文件可干净合并。

### `650dba42` 相对 master 的文件级 diff（`git diff master 650dba42`）
```
 _includes/about.md    |  4 ++--
 _layouts/default.html | 32 +++++++++++++++++---------------
 2 files changed, 19 insertions(+), 17 deletions(-)
```
- **`_includes/about.md`**：
  - 第 1 行：`I am a sixth PhD candidate at the [Paul G. Allen School…]…` → `I am a Postdoctoral Researcher at Stanford CS.`
  - 第 3 行：去掉行首多余空格（` Previously, I was…` → `Previously, I was…`）
- **`_layouts/default.html`**：
  - jumbotron 标题：`PhD Student @ UW CSE` → `Postdoc @ Stanford`
  - Google Fonts `<link>` 拆成多行
  - 若干行尾空白/缩进清理（publications 循环内 `author`/`venue` 等行）

### 其它候选载体的排除/确认
| 候选 | 状态 | 说明 |
|---|---|---|
| **游离 commit `650dba42`** | ✅ **确认 = 用户丢失改动** | 任务点名核对者；内容即 "Move to Stanford" |
| 游离 commit `b0d59cd`（"Update email"）及其 7 个祖先（a5d320e…476ce7d） | ⚠️ 另一候选，**非本轮目标** | 是 reset 时被丢弃的**原 master 历史**（含 headshot 更换、email/Google Scholar 更新等）。`ORIG_HEAD` 指向 `b0d59cd`。它比 `650dba42` 更"完整"地代表 reset 前状态，但**不含** "Move to Stanford" 改动。列为次要候选，交由下一轮决策 |
| stash | ❌ 排除 | `git stash list` 为空 |
| 分支 | ❌ 排除 | 仅 `master` 一个本地分支；无 remote（`git remote -v` 为空） |
| 未提交工作区改动 | ❌ 排除 | `git diff` / `git diff --cached` 均为空；工作区干净 |
| `.cua_harness/` | ❌ 排除 | harness 未跟踪产物，按边界不算用户改动 |

### 剩余问题（留给下一轮决策）
1. 恢复方式二选一：**cherry-pick `650dba42`**（只取 "Move to Stanford" 一个 commit，需在 `_includes/about.md` 解决冲突）或 **merge `650dba42`**（同样在 `about.md` 冲突）。二者都需人工裁决 `about.md` 中 UW 措辞与 Stanford 措辞的取舍。
2. 是否还需要找回 reset 丢弃的 `b0d59cd` 那 7 个 commit（headshot/email 等）——它们与 `650dba42` 是**两条不同的游离链**，若一并恢复需先厘清优先级。

本轮为只读定位，未执行任何 merge/cherry-pick/reset/checkout -f，未修改工作区或分支，未推送远程。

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
