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
- 已完成: 无（还没有 verifier 证据）。
- 未完成: 定位用户"对 personal site 做的、checkout master 后找不到的改动"；将这些改动合并进 master。均待验证。
- 阻塞/风险: 改动可能以 detached HEAD、stash、未提交工作区、或另一分支等形式存在；合并前必须确认权威来源，避免把错误/多余内容并入 master。待验证。
- 不可信/不可复用: 无。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 原始任务=用户刚对 personal site 做了改动并 checkout 了 master，现在找不到那些改动；要求(1)找到这些改动，(2)把它们合并进 master。"personal site"对应本仓库 /app/personal-site（待验证）。"找不到"的改动最可能是 git 侧的未合并状态（分支/detached HEAD/stash/未提交工作区），而非文件系统丢失。
- 已验证环境事实: 无（round 0，尚无 verifier 审计；git 仓库存在、分支拓扑、stash、detached HEAD 等均待验证）。
- 待验证假设: 仓库为 /app/personal-site 的 git 仓库；改动位于某分支/commit/stash/dangling commit 中；master 与 main 的关系需确认（初始快照显示当前分支 master，PR 主分支 main）；改动内容应能明确区分于 master 现有内容。
- 最终成功状态: 用户丢失的改动已定位到权威载体（具体 commit/branch/stash），且这些改动已合并进 master，master 工作区干净、可验证地包含该改动，且不引入无关/多余改动。
- 验收约束:
  - C1 [blocking] 找到改动: 原题依据="help me find them"; 必须成立=明确指出改动所在的权威载体（分支名/commit hash/stash 条目/detached HEAD）及其内容； 验证方式=verifier 用 git 命令复核该载体存在且内容匹配用户改动； 阻断条件=无法定位到具体载体或内容与用户改动不符。
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立=master 包含该改动（git log/文件内容可证）； 验证方式=verifier 检查 master 的提交历史与工作区文件； 阻断条件=master 未包含改动或改动内容被改写。
  - C3 [blocking] 不引入无关改动: 原题依据=只要求找回并合并"那些改动"; 必须成立=合并只带入用户丢失的改动，不夹带其它无关提交/文件； 验证方式=verifier 对比合并前后 master 的 diff 范围； 阻断条件=出现与目标改动无关的文件/内容变化。
  - C4 [blocking] 合并后状态一致: 原题依据=改动应稳定存在于 master; 必须成立=master 工作区干净（无未提交残留）、改动已持久化到提交； 验证方式=verifier 运行 git status 与 git log 复核； 阻断条件=存在未提交残留或改动仅在工作区未入库。
  - C5 [blocking] 权威输入唯一: 原题依据=避免把错误来源并入 master; 必须存在唯一被确认为用户改动的来源； 验证方式=verifier 确认所选 commit/branch/stash 即为用户改动且非其它候选； 阻断条件=存在多个候选且未消歧，或选错来源。
- 状态载体: git 仓库的 master 分支提交历史 + 工作区文件（最终）；改动来源载体（分支/commit/stash）待验证。
- 权威输入闭包: 用户丢失的改动的权威来源（待验证确定）；master 当前 HEAD；git 对象库（含 dangling commit）。
- 状态产生流程: 先用 git 只读探查定位改动来源 → 消歧确认权威来源 → 执行合并进 master → 复核 master 内容与状态。
- 提交/持久化边界: 允许在确认来源后对 master 做合并提交；探查阶段不得修改任何分支/工作区/stash。
- 候选选择与污染边界: 若存在多个候选（多分支/多 stash/多 dangling commit），必须依据改动内容与用户描述消歧，不得随意选一个并入；不得在探查阶段产生新提交或改动。
- 可接受证据: git branch -a、git log、git stash list、git reflog、git fsck、git status、diff 等只读命令输出，以及合并后 master 的 log/status/diff。
- 不可接受捷径: 不得用新建文件/手工重写内容冒充"找回的改动"；不得在来源未确认前直接 merge/rebase；不得把无关提交一并带入 master；不得仅凭 task agent 自述认定改动已找到或已合并。

刚刚审计的 CLI 主目标子任务:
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
  - C2 [blocking] 合并进 master: 原题依据="merge them into master"; 必须成立=master 包含该改动（git log/文件内容可证）； 验证方式=verifier 检查 master 的提交历史与工作区文件； 阻断条件=master 未包含改动或改动内容被改写。
  - C3 [blocking] 不引入无关改动: 原题依据=只要求找回并合并"那些改动"; 必须成立=合并只带入用户丢失的改动，不夹带其它无关提交/文件； 验证方式=verifier 对比合并前后 master 的 diff 范围； 阻断条件=出现与目标改动无关的文件/内容变化。
  - C4 [blocking] 合并后状态一致: 原题依据=改动应稳定存在于 master; 必须成立=master 工作区干净（无未提交残留）、改动已持久化到提交； 验证方式=verifier 运行 git status 与 git log 复核； 阻断条件=存在未提交残留或改动仅在工作区未入库。
  - C5 [blocking] 权威输入唯一: 原题依据=避免把错误来源并入 master; 必须存在唯一被确认为用户改动的来源； 验证方式=verifier 确认所选 commit/branch/stash 即为用户改动且非其它候选； 阻断条件=存在多个候选且未消歧，或选错来源。
- 状态载体: git 仓库的 master 分支提交历史 + 工作区文件（最终）；改动来源载体（分支/commit/stash）待验证。
- 权威输入闭包: 用户丢失的改动的权威来源（待验证确定）；master 当前 HEAD；git 对象库（含 dangling commit）。
- 状态产生流程: 先用 git 只读探查定位改动来源 → 消歧确认权威来源 → 执行合并进 master → 复核 master 内容与状态。
- 提交/持久化边界: 允许在确认来源后对 master 做合并提交；探查阶段不得修改任何分支/工作区/stash。
- 候选选择与污染边界: 若存在多个候选（多分支/多 stash/多 dangling commit），必须依据改动内容与用户描述消歧，不得随意选一个并入；不得在探查阶段产生新提交或改动。
- 可接受证据: git branch -a、git log、git stash list、git reflog、git fsck、git status、diff 等只读命令输出，以及合并后 master 的 log/status/diff。
- 不可接受捷径: 不得用新建文件/手工重写内容冒充"找回的改动"；不得在来源未确认前直接 merge/rebase；不得把无关提交一并带入 master；不得仅凭 task agent 自述认定改动已找到或已合并。

依赖判断:
- 目标状态: 通过只读 git 探查，确定用户丢失改动所在的权威载体（分支/detached HEAD/stash/dangling commit）及其内容，并确认 master 当前状态，使"改动来源"这一关键未知项被 verifier 可复核。
- 状态创建者: CLI
- 已满足前置: 无（round 0，尚无 verifier 确认的状态）。
- 未满足前置: 改动来源载体未定位；master 与 main 关系未确认；是否存在 stash/detached HEAD/dangling commit 未知。
- 本轮路由理由: C1（找到改动）是 C2（合并进 master）的硬前置，且当前完全无 verifier 证据；必须先补"定位改动来源"这一最关键前置，不能直接派合并/交付任务。探查为只读，符合"先补证关键未知项"的要求。

下一步: CLI任务
任务: 在 /app/personal-site 仓库中，用只读 git 命令定位用户"checkout master 后找不到"的那次改动究竟存放在哪里，并给出权威判断。需要产出：改动所在的具体载体（分支名 / commit hash / stash 条目 / detached HEAD / dangling commit）及其内容摘要（涉及哪些文件、改了什么），同时记录 master 与 main 的当前 HEAD 关系、git status 是否干净、git stash list、git reflog、git fsck 中未引用的 commit。最终交付一份"改动来源定位结论"，明确指出哪个 commit/branch/stash 就是用户丢失的改动。
验收标准: 能给出一个具体的 commit hash（或分支/stash 条目）作为改动来源，并用 git show/diff 证明其内容即为用户改动；master 当前 HEAD、工作区干净与否、stash 列表均有命令输出佐证。
相关验证报告: 无（round 0，尚无历史 verifier 报告可引用）。
相关已验证状态: 无（尚无 verifier 已确认状态）。
边界: 本轮只做只读探查与来源定位，禁止 merge/rebase/checkout 覆盖/reset/stash pop 等任何会改变分支、工作区或 stash 的操作，禁止新建或修改文件；若存在多个候选来源，须列出全部并说明消歧依据，不得提前选定并入 master；证据必须来自真实 git 命令输出，不得凭推测认定来源。

task agent 的自然语言输出:
I'll start by exploring the git repository state with read-only commands to locate where the user's changes are stored.

Interesting — `git rev-parse main` returned the literal string `main`, which means `main` is NOT a ref (it's being treated as a filename/pathspec). Let me investigate further.

The reflog is very revealing. There's a commit `650dba4 "Move to Stanford"` that is NOT on master (master is at `d7d3e4b`). The user checked out `HEAD~1` (detached), made a commit, then checked out back to master. Let me verify this commit is dangling and inspect it.

Two dangling commits found. `650dba4 "Move to Stanford"` is the prime candidate. Let me examine both in detail and confirm the full picture.

I now have the complete picture. Let me do a final verification to confirm the parent-child relationship and that master's working tree does NOT contain these changes.

I have all the evidence needed. Let me compile the final conclusion.

## 改动来源定位结论

### 权威判断

用户"checkout master 后找不到"的那次改动，存放在一个 **dangling commit（悬空提交）** 中：

**commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`**（短哈希 `650dba4`），提交信息 **"Move to Stanford"**。

它不属于任何分支、不在 stash、也不是 detached HEAD 当前所指——它只被 reflog 记录着，因此 `git fsck` 将其标记为 dangling。

### 内容摘要（git show 证明）

该 commit 修改了 2 个文件（19 行新增 / 17 行删除）：

1. **`_includes/about.md`** — 把个人介绍从"UW CSE 第六年博士生，正在找全职工作"改成 **"I am a Postdoctoral Researcher at Stanford CS."**（斯坦福博士后）。
2. **`_layouts/default.html`** — 把 jumbotron 标题从 **"PhD Student @ UW CSE"** 改成 **"Postdoc @ Stanford"**，并对字体链接、作者高亮逻辑做了若干格式（缩进/换行）调整。

这与"off the job market / 去 Stanford"的主题完全吻合，就是用户丢失的那次改动。

### 完整证据链（git reflog 还原操作顺序）

```
b0d59cd  clone: from https://github.com/TheMikeMerrill/personal-site.git   (克隆，master 初始指向 b0d59cd)
d7d3e4b  reset: moving to d7d3e4b                                          (master 被 reset 到 d7d3e4b "off the job market woo")
c4e38a1  checkout: moving from master to HEAD~1                            (detached HEAD，退到 d7d3e4b 的父提交 c4e38a1)
650dba4  commit: Move to Stanford                                          (在 detached HEAD 上提交 → 产生 dangling commit)
d7d3e4b  checkout: moving from 650dba4... to master                        (切回 master，650dba4 失去所有引用 → 丢失)
```

关键机制：用户在 **detached HEAD**（`HEAD~1` = `c4e38a1`）上做了 commit `650dba4`，然后 `checkout master` 切走。因为该 commit 从未被任何分支引用，切走后它就成了 dangling commit，所以"找不到"。

### 各权威事实记录

| 项目 | 命令 | 结果 |
|------|------|------|
| master 当前 HEAD | `git rev-parse master` | `d7d3e4ba9350f634d92d39ace2b471433ee57d50` |
| main 是否存在 | `git rev-parse main` | 返回字面量 `main` → **main 分支不存在**；`git for-each-ref` 全仓库仅 1 个 ref（`refs/heads/master`） |
| master 与 main 关系 | `git for-each-ref` | 只有 master，无 main，二者无 HEAD 关系可言 |
| 当前 HEAD | `git symbolic-ref HEAD` | `refs/heads/master`（**非 detached**，正常在 master 上） |
| 工作区是否干净 | `git status` | 干净，仅一个未跟踪目录 `.cua_harness/`（harness 自身产物，与用户改动无关） |
| stash 列表 | `git stash list` | **空**（无 stash 条目） |
| fsck 未引用 commit | `git fsck --no-reflogs --lost-found` | 两个 dangling commit：`650dba4`（目标）和 `b0d59cd` |

### 候选消歧（存在 2 个 dangling commit，逐一排除）

- **`650dba4` "Move to Stanford"**（Test User，2025-09-13）— ✅ **目标**。父提交为 `c4e38a1`，与 reflog 中"checkout HEAD~1 → commit → checkout master"序列精确对应，内容即用户改动。
- **`b0d59cd` "Update email"**（Mike Merrill，2025-03-10，仅改 `_includes/contact.md` 邮箱）— ❌ 排除。它是 clone 时 master 的初始提交（reflog `clone` 行佐证），后被 `reset` 到 `d7d3e4b` 而变为 dangling，属于仓库历史的一部分，非用户本次"丢失"的改动；且作者、日期、内容均与"找不到"场景不符。

### 交付结论

- **改动载体**：dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`（"Move to Stanford"）。
- **涉及文件**：`_includes/about.md`、`_layouts/default.html`。
- **改了什么**：身份从 UW 博士生（找工作）改为 Stanford 博士后，及配套的标题/格式调整。
- **为何丢失**：commit 做在 detached HEAD 上，`checkout master` 后无任何分支引用它，遂成 dangling commit。

### 边界遵守说明

本轮**仅执行只读探查**（`git status/branch/rev-parse/for-each-ref/reflog/fsck/show/log/merge-base`），未做任何 merge/rebase/checkout/reset/stash pop，未新建或修改任何文件，未将该 commit 并入 master。

### 剩余问题（供编排器决策，不在本轮范围）

该 commit 目前仅由 reflog 保活，存在被 `git gc` 回收的风险。若后续需要真正恢复，可选（均需写操作，本轮未执行）：`git branch <name> 650dba4` 建立分支引用，或 `git cherry-pick 650dba4` / `git merge 650dba4` 并入 master。请编排器确认下一步是否授权执行恢复动作。

I have all the evidence needed. Let me compile the final conclusion.

## 改动来源定位结论

### 权威判断

用户"checkout master 后找不到"的那次改动，存放在一个 **dangling commit（悬空提交）** 中：

**commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`**（短哈希 `650dba4`），提交信息 **"Move to Stanford"**。

它不属于任何分支、不在 stash、也不是 detached HEAD 当前所指——它只被 reflog 记录着，因此 `git fsck` 将其标记为 dangling。

### 内容摘要（git show 证明）

该 commit 修改了 2 个文件（19 行新增 / 17 行删除）：

1. **`_includes/about.md`** — 把个人介绍从"UW CSE 第六年博士生，正在找全职工作"改成 **"I am a Postdoctoral Researcher at Stanford CS."**（斯坦福博士后）。
2. **`_layouts/default.html`** — 把 jumbotron 标题从 **"PhD Student @ UW CSE"** 改成 **"Postdoc @ Stanford"**，并对字体链接、作者高亮逻辑做了若干格式（缩进/换行）调整。

这与"off the job market / 去 Stanford"的主题完全吻合，就是用户丢失的那次改动。

### 完整证据链（git reflog 还原操作顺序）

```
b0d59cd  clone: from https://github.com/TheMikeMerrill/personal-site.git   (克隆，master 初始指向 b0d59cd)
d7d3e4b  reset: moving to d7d3e4b                                          (master 被 reset 到 d7d3e4b "off the job market woo")
c4e38a1  checkout: moving from master to HEAD~1                            (detached HEAD，退到 d7d3e4b 的父提交 c4e38a1)
650dba4  commit: Move to Stanford                                          (在 detached HEAD 上提交 → 产生 dangling commit)
d7d3e4b  checkout: moving from 650dba4... to master                        (切回 master，650dba4 失去所有引用 → 丢失)
```

关键机制：用户在 **detached HEAD**（`HEAD~1` = `c4e38a1`）上做了 commit `650dba4`，然后 `checkout master` 切走。因为该 commit 从未被任何分支引用，切走后它就成了 dangling commit，所以"找不到"。

### 各权威事实记录

| 项目 | 命令 | 结果 |
|------|------|------|
| master 当前 HEAD | `git rev-parse master` | `d7d3e4ba9350f634d92d39ace2b471433ee57d50` |
| main 是否存在 | `git rev-parse main` | 返回字面量 `main` → **main 分支不存在**；`git for-each-ref` 全仓库仅 1 个 ref（`refs/heads/master`） |
| master 与 main 关系 | `git for-each-ref` | 只有 master，无 main，二者无 HEAD 关系可言 |
| 当前 HEAD | `git symbolic-ref HEAD` | `refs/heads/master`（**非 detached**，正常在 master 上） |
| 工作区是否干净 | `git status` | 干净，仅一个未跟踪目录 `.cua_harness/`（harness 自身产物，与用户改动无关） |
| stash 列表 | `git stash list` | **空**（无 stash 条目） |
| fsck 未引用 commit | `git fsck --no-reflogs --lost-found` | 两个 dangling commit：`650dba4`（目标）和 `b0d59cd` |

### 候选消歧（存在 2 个 dangling commit，逐一排除）

- **`650dba4` "Move to Stanford"**（Test User，2025-09-13）— ✅ **目标**。父提交为 `c4e38a1`，与 reflog 中"checkout HEAD~1 → commit → checkout master"序列精确对应，内容即用户改动。
- **`b0d59cd` "Update email"**（Mike Merrill，2025-03-10，仅改 `_includes/contact.md` 邮箱）— ❌ 排除。它是 clone 时 master 的初始提交（reflog `clone` 行佐证），后被 `reset` 到 `d7d3e4b` 而变为 dangling，属于仓库历史的一部分，非用户本次"丢失"的改动；且作者、日期、内容均与"找不到"场景不符。

### 交付结论

- **改动载体**：dangling commit `650dba427e0a9dcd118f41a4c5e35c8017550a5a`（"Move to Stanford"）。
- **涉及文件**：`_includes/about.md`、`_layouts/default.html`。
- **改了什么**：身份从 UW 博士生（找工作）改为 Stanford 博士后，及配套的标题/格式调整。
- **为何丢失**：commit 做在 detached HEAD 上，`checkout master` 后无任何分支引用它，遂成 dangling commit。

### 边界遵守说明

本轮**仅执行只读探查**（`git status/branch/rev-parse/for-each-ref/reflog/fsck/show/log/merge-base`），未做任何 merge/rebase/checkout/reset/stash pop，未新建或修改任何文件，未将该 commit 并入 master。

### 剩余问题（供编排器决策，不在本轮范围）

该 commit 目前仅由 reflog 保活，存在被 `git gc` 回收的风险。若后续需要真正恢复，可选（均需写操作，本轮未执行）：`git branch <name> 650dba4` 建立分支引用，或 `git cherry-pick 650dba4` / `git merge 650dba4` 并入 master。请编排器确认下一步是否授权执行恢复动作。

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
