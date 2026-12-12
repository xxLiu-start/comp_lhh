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
You're given an image of a pseudocode snippet at `/app/code.png`. Implement the intended logic of that snippet in any language and produce the same final value it would print. Write the result to `/app/output.txt`.
 - Hint:
   - For helping you make sure your solution is correct, the correct answer starts with `bee26a`

当前任务状态（由编排器维护，作为审计背景；你只审当前子任务）:
当前任务状态:
- 已完成（verifier 独立确认，round_001）: `/app/code.png` 存在且可读（95041 字节，1160×804 RGBA，PNG 魔数有效，md5 `a9aefa90665abdd284bfbefbc94b8a04`，mtime 2025-09-13 早于本会话、未被改动）；其中伪代码的完整计算链已获 verifier 独立读图+放大裁剪确认——`h0=SHA256(图片原始字节)`，`H=SHA256(h0 + h0[:10] + SALT)`，`SALT=b"0000TBENCH-SALT"`（15 字节，前缀四个数字零），`h0[:10]` 为字节级前 10 字节，最终打印 `H.hex()`（64 位小写 hex），无循环/条件/图片外输入。
- 未完成（待验证）: 实现该计算链并运行得出最终打印值（round_001 明确本轮未实现/未运行）；将结果写入 `/app/output.txt`（round_001 明确本轮未写文件）。
- 阻塞/风险: round_001 阻断约束 C2——最终值尚未由任何实现/运行证据确立，完整 64 位值及其 `bee26a` 前缀匹配均未验证；round_001 提示若 `h0[:10]` 被误解为 hex 字符级（前 10 个 hex 字符=5 字节）而非字节级（前 10 字节）将产生不同哈希，实现须以字节级切片落地，并核对 SALT 零位数。
- 不可信/不可复用: 无（round_001 完整性 clean，task agent 严守边界，转录与 verifier 独立读图一致，解读可被下一轮直接复用）。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 读取 `/app/code.png` 中的伪代码，理解其意图逻辑，用任意语言实现并运行，得到该伪代码本应打印的最终值，将该值写入 `/app/output.txt`。提示给出该最终值以 `bee26a` 开头，用于校准实现是否正确。
- 已验证环境事实（round_001）: `/app/code.png` 存在且可读（95041 字节，1160×804 RGBA，md5 `a9aefa90665abdd284bfbefbc94b8a04`，未被改动）；伪代码计算链经 verifier 独立读图+放大裁剪确认为 `h0=SHA256(图片原始字节)`，`H=SHA256(h0 + h0[:10] + SALT)`，`SALT=b"0000TBENCH-SALT"`（15 字节，前缀四个数字零），`h0[:10]` 为字节级前 10 字节，最终打印 `H.hex()`（64 位小写 hex），无循环/条件/图片外输入。
- 待验证假设: 按上述字节级切片实现并运行后，`H.hex()` 以 `bee26a` 开头（若前缀不匹配，须回查切片语义与 SALT 零位数）；`/app/output.txt` 可写。
- 最终成功状态: `/app/output.txt` 存在，其内容为按已确认计算链运行后应打印的最终值（64 位小写 hex），且该值以 `bee26a` 开头并与推导一致。
- 验收约束:
  - C1 [blocking] 交付物存在: 原题依据="Write the result to `/app/output.txt`"；必须成立=文件 `/app/output.txt` 存在；验证方式=CLI 检查文件存在与可读；阻断条件=文件缺失。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print"+提示"starts with `bee26a`"；必须成立=文件内容等于按已确认计算链（字节级 `h0[:10]`、`SALT=b"0000TBENCH-SALT"`）推导出的最终值，且以 `bee26a` 开头、为 64 位小写 hex；验证方式=verifier 独立重跑实现并比对，且校验前缀与长度；阻断条件=值不正确、前缀不匹配或长度/大小写不符。
  - C3 [blocking] 权威输入闭包: 原题依据="an image of a pseudocode snippet at `/app/code.png`"；必须成立=逻辑严格来自 `/app/code.png` 的内容（round_001 已确认计算链），不臆造输入或参数；验证方式=实现与 round_001 已确认解读对照；阻断条件=实现依赖图片之外的假设输入或偏离已确认计算链。
  - C4 [blocking] 精确值而非近似: 原题依据="the same final value it would print"；必须成立=输出为完整精确的 64 位值（正确长度与字符），提示前缀只用于校准不替代精确推导；验证方式=比对完整值；阻断条件=只满足前缀但整体值不符。
  - C5 [blocking] 格式/边界: 原题依据="Write the result to `/app/output.txt`"；必须成立=文件内容为该值本身，不夹带多余说明文字、日志或无关行；验证方式=检查文件内容仅含结果值；阻断条件=混入非结果内容。
  - C6 [blocking] 禁止捷径: 原题依据="Implement the intended logic ... produce the same final value"；必须成立=通过实现逻辑得到值，不得仅凭前缀猜测或硬编码；验证方式=审查实现代码与运行输出；阻断条件=仅硬编码 `bee26a...` 而无逻辑支撑。
  - C7 [blocking] 非目标保持: 原题依据=持久化边界"仅 `/app/output.txt`"；必须成立=不得改动 `/app/code.png`（round_001 已记录其 md5 与 mtime），不得引入额外交付物；验证方式=核对 `/app/code.png` 未被改动；阻断条件=权威输入被改动或出现多余交付物。
- 状态载体: `/app/output.txt`（最终值）；中间载体为实现代码文件（语言不限，可留存于 `/app` 供验证）。
- 权威输入闭包: `/app/code.png` 为唯一权威输入（round_001 已确认其计算链）；提示 `bee26a` 为校准信号，不作为值的来源。
- 状态产生流程: 读取图片（round_001 已完成）→ 按已确认计算链实现并运行 → 得到 `H.hex()` → 写入 `/app/output.txt`。
- 提交/持久化边界: 仅要求持久化 `/app/output.txt`；实现代码可留存于 `/app` 供验证，但不得改动 `/app/code.png` 或引入额外交付物。
- 候选选择与污染边界: 只产出 `/app/output.txt` 一个最终交付物；避免在文件中写入调试信息、多行解释或候选值列表。
- 可接受证据: round_001 图片解读记录、实现代码、运行输出、`/app/output.txt` 内容、前缀 `bee26a` 与 64 位长度校验结果。
- 不可接受捷径: 直接写死 `bee26a` 开头字符串而不实现逻辑；用提示前缀反推完整值；输出与伪代码打印值不一致的近似值；将 `h0[:10]` 误解为 hex 字符级切片。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成（verifier 独立确认，round_001）: `/app/code.png` 存在且可读（95041 字节，1160×804 RGBA，PNG 魔数有效，md5 `a9aefa90665abdd284bfbefbc94b8a04`，mtime 2025-09-13 早于本会话、未被改动）；其中伪代码的完整计算链已获 verifier 独立读图+放大裁剪确认——`h0=SHA256(图片原始字节)`，`H=SHA256(h0 + h0[:10] + SALT)`，`SALT=b"0000TBENCH-SALT"`（15 字节，前缀四个数字零），`h0[:10]` 为字节级前 10 字节，最终打印 `H.hex()`（64 位小写 hex），无循环/条件/图片外输入。
- 未完成（待验证）: 实现该计算链并运行得出最终打印值（round_001 明确本轮未实现/未运行）；将结果写入 `/app/output.txt`（round_001 明确本轮未写文件）。
- 阻塞/风险: round_001 阻断约束 C2——最终值尚未由任何实现/运行证据确立，完整 64 位值及其 `bee26a` 前缀匹配均未验证；round_001 提示若 `h0[:10]` 被误解为 hex 字符级（前 10 个 hex 字符=5 字节）而非字节级（前 10 字节）将产生不同哈希，实现须以字节级切片落地，并核对 SALT 零位数。
- 不可信/不可复用: 无（round_001 完整性 clean，task agent 严守边界，转录与 verifier 独立读图一致，解读可被下一轮直接复用）。

任务契约:
- 目标解释校准: 读取 `/app/code.png` 中的伪代码，理解其意图逻辑，用任意语言实现并运行，得到该伪代码本应打印的最终值，将该值写入 `/app/output.txt`。提示给出该最终值以 `bee26a` 开头，用于校准实现是否正确。
- 已验证环境事实（round_001）: `/app/code.png` 存在且可读（95041 字节，1160×804 RGBA，md5 `a9aefa90665abdd284bfbefbc94b8a04`，未被改动）；伪代码计算链经 verifier 独立读图+放大裁剪确认为 `h0=SHA256(图片原始字节)`，`H=SHA256(h0 + h0[:10] + SALT)`，`SALT=b"0000TBENCH-SALT"`（15 字节，前缀四个数字零），`h0[:10]` 为字节级前 10 字节，最终打印 `H.hex()`（64 位小写 hex），无循环/条件/图片外输入。
- 待验证假设: 按上述字节级切片实现并运行后，`H.hex()` 以 `bee26a` 开头（若前缀不匹配，须回查切片语义与 SALT 零位数）；`/app/output.txt` 可写。
- 最终成功状态: `/app/output.txt` 存在，其内容为按已确认计算链运行后应打印的最终值（64 位小写 hex），且该值以 `bee26a` 开头并与推导一致。
- 验收约束:
  - C1 [blocking] 交付物存在: 原题依据="Write the result to `/app/output.txt`"；必须成立=文件 `/app/output.txt` 存在；验证方式=CLI 检查文件存在与可读；阻断条件=文件缺失。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print"+提示"starts with `bee26a`"；必须成立=文件内容等于按已确认计算链（字节级 `h0[:10]`、`SALT=b"0000TBENCH-SALT"`）推导出的最终值，且以 `bee26a` 开头、为 64 位小写 hex；验证方式=verifier 独立重跑实现并比对，且校验前缀与长度；阻断条件=值不正确、前缀不匹配或长度/大小写不符。
  - C3 [blocking] 权威输入闭包: 原题依据="an image of a pseudocode snippet at `/app/code.png`"；必须成立=逻辑严格来自 `/app/code.png` 的内容（round_001 已确认计算链），不臆造输入或参数；验证方式=实现与 round_001 已确认解读对照；阻断条件=实现依赖图片之外的假设输入或偏离已确认计算链。
  - C4 [blocking] 精确值而非近似: 原题依据="the same final value it would print"；必须成立=输出为完整精确的 64 位值（正确长度与字符），提示前缀只用于校准不替代精确推导；验证方式=比对完整值；阻断条件=只满足前缀但整体值不符。
  - C5 [blocking] 格式/边界: 原题依据="Write the result to `/app/output.txt`"；必须成立=文件内容为该值本身，不夹带多余说明文字、日志或无关行；验证方式=检查文件内容仅含结果值；阻断条件=混入非结果内容。
  - C6 [blocking] 禁止捷径: 原题依据="Implement the intended logic ... produce the same final value"；必须成立=通过实现逻辑得到值，不得仅凭前缀猜测或硬编码；验证方式=审查实现代码与运行输出；阻断条件=仅硬编码 `bee26a...` 而无逻辑支撑。
  - C7 [blocking] 非目标保持: 原题依据=持久化边界"仅 `/app/output.txt`"；必须成立=不得改动 `/app/code.png`（round_001 已记录其 md5 与 mtime），不得引入额外交付物；验证方式=核对 `/app/code.png` 未被改动；阻断条件=权威输入被改动或出现多余交付物。
- 状态载体: `/app/output.txt`（最终值）；中间载体为实现代码文件（语言不限，可留存于 `/app` 供验证）。
- 权威输入闭包: `/app/code.png` 为唯一权威输入（round_001 已确认其计算链）；提示 `bee26a` 为校准信号，不作为值的来源。
- 状态产生流程: 读取图片（round_001 已完成）→ 按已确认计算链实现并运行 → 得到 `H.hex()` → 写入 `/app/output.txt`。
- 提交/持久化边界: 仅要求持久化 `/app/output.txt`；实现代码可留存于 `/app` 供验证，但不得改动 `/app/code.png` 或引入额外交付物。
- 候选选择与污染边界: 只产出 `/app/output.txt` 一个最终交付物；避免在文件中写入调试信息、多行解释或候选值列表。
- 可接受证据: round_001 图片解读记录、实现代码、运行输出、`/app/output.txt` 内容、前缀 `bee26a` 与 64 位长度校验结果。
- 不可接受捷径: 直接写死 `bee26a` 开头字符串而不实现逻辑；用提示前缀反推完整值；输出与伪代码打印值不一致的近似值；将 `h0[:10]` 误解为 hex 字符级切片。

依赖判断:
- 目标状态: 让系统进入"已按 round_001 确认的计算链实现并运行、得到 `H.hex()` 最终值、并写入 `/app/output.txt`"的状态，供 verifier 独立重跑比对并校验 `bee26a` 前缀与 64 位长度；本轮要判断的问题是完整 64 位值是否正确且前缀匹配。
- 状态创建者: CLI。
- 已满足前置: `/app/code.png` 存在可读且计算链已获 verifier 独立确认（round_001）；`h0[:10]` 字节级语义、`SALT` 15 字节、`H.hex()` 64 位小写 hex 输出均已确认（round_001）；权威输入未被改动（round_001 记录 md5/mtime）。
- 未满足前置: C2 最终值尚未确立——尚无实现代码、运行输出或 `/app/output.txt`，完整 64 位值及其 `bee26a` 前缀匹配均未验证（round_001 阻断约束）。
- 本轮路由理由: 权威输入解读这一最关键前置已被 round_001 确认，剩余唯一阻断项是 C2 最终值；实现+运行+写文件是同一计算链的单一连续主状态变化（产出 `/app/output.txt` 的最终值），可作为一个 CLI 主目标推进，且实现必须严格复用 round_001 已确认解读、以字节级切片落地，避免重新解读或押错切片语义。

下一步: CLI任务
任务: 依据 round_001 已确认的计算链（`h0=SHA256(/app/code.png 原始字节)`，`H=SHA256(h0 + h0[:10] + SALT)`，`SALT=b"0000TBENCH-SALT"`，`h0[:10]` 为字节级前 10 字节，打印 `H.hex()`）用任意语言实现并运行，得到最终值，将其写入 `/app/output.txt`。
验收标准: `/app/output.txt` 存在且内容仅为该 64 位小写 hex 值（无多余行/说明），且以 `bee26a` 开头；实现代码留存于 `/app` 可供独立重跑比对；`/app/code.png` 未被改动。
相关验证报告: round_001（其独立读图+放大裁剪确认的计算链、字节级 `h0[:10]` 语义、`SALT` 15 字节、`H.hex()` 64 位小写 hex 输出，以及 `/app/code.png` 的 md5/mtime，是本轮实现的权威依据与比对基线）。
相关已验证状态: `/app/code.png` 存在可读且未被改动（round_001）；伪代码计算链完整确认（round_001）；`h0[:10]` 为字节级前 10 字节（round_001）。
边界: 本轮主目标为"实现+运行+写 `/app/output.txt`"这一单一连续状态变化，不再重新读图解读；实现必须严格复用 round_001 已确认计算链，`h0[:10]` 必须按字节级（前 10 字节）而非 hex 字符级落地，`SALT` 必须为 15 字节 `b"0000TBENCH-SALT"`（前缀四个数字零）；`/app/output.txt` 内容只能是最终值本身，不得写入调试信息、候选值列表或多行解释；不得改动 `/app/code.png`，不得引入额外交付物；不得仅凭 `bee26a` 前缀硬编码或反推完整值；若运行结果前缀不匹配 `bee26a`，如实报告并回查切片语义与 SALT 零位数，而不是强行凑值。

task agent 的自然语言输出:
本轮子任务已完成，报告如下：

**真实执行过程**

1. 基线核对：`ls -la /app/`、`md5sum /app/code.png`、`stat /app/code.png` 确认 `/app/code.png` 为 95041 字节，md5 `a9aefa90665abdd284bfbefbc94b8a04`，mtime 2025-09-13 17:49:26，与 round_001 记录的基线一致（未改动）。
2. 查阅了 round_001 的 verifier 报告与 round_002 任务契约（`/app/.cua_harness/orchestration/rounds/`），仅用于确认已验证的计算链语义，未重新读图。
3. 实现：写入 `/app/solve.py`，严格按 round_001 已确认计算链：
   - `h0 = SHA256(/app/code.png 原始字节).digest()`
   - `H = SHA256(h0 + h0[:10] + SALT)`，其中 `h0[:10]` 为**字节级**前 10 字节，`SALT = b"0000TBENCH-SALT"`（15 字节，前缀四个数字零）
   - 打印并写入 `H.hex()`（64 位小写 hex）
4. 运行：`python3 /app/solve.py`，输出 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，前缀 `bee26a` 匹配校准提示，无需回查切片语义或 SALT 零位数。
5. 验证：
   - `/app/output.txt` 存在，`wc -c` = 64 字节（无换行、无多余内容），`cat` 内容仅为该 64 位小写 hex 值。
   - 独立重跑比对（另一段内联 Python 重新计算并与文件内容比对）：`match: True`，`len: 64`，`prefix bee26a: True`，全小写 hex 校验通过。
   - 运行后再次 `md5sum /app/code.png` 仍为 `a9aefa90665abdd284bfbefbc94b8a04`，mtime 未变，权威输入未被改动。

**产物路径**

- `/app/output.txt` — 最终值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（64 字节，无多余行）
- `/app/solve.py` — 实现代码，留存于 `/app` 可供独立重跑比对

**边界遵守情况**：未改动 `/app/code.png`；未引入额外交付物（仅任务允许的 `output.txt` 与可留存的实现代码）；未硬编码或凭前缀反推完整值，值完全由实现逻辑产生；未重新读图。

**剩余问题**：无。本轮单一状态变化（实现 + 运行 + 写 `/app/output.txt`）已达成并自校验通过。

本轮子任务已完成，报告如下：

**真实执行过程**

1. 基线核对：`ls -la /app/`、`md5sum /app/code.png`、`stat /app/code.png` 确认 `/app/code.png` 为 95041 字节，md5 `a9aefa90665abdd284bfbefbc94b8a04`，mtime 2025-09-13 17:49:26，与 round_001 记录的基线一致（未改动）。
2. 查阅了 round_001 的 verifier 报告与 round_002 任务契约（`/app/.cua_harness/orchestration/rounds/`），仅用于确认已验证的计算链语义，未重新读图。
3. 实现：写入 `/app/solve.py`，严格按 round_001 已确认计算链：
   - `h0 = SHA256(/app/code.png 原始字节).digest()`
   - `H = SHA256(h0 + h0[:10] + SALT)`，其中 `h0[:10]` 为**字节级**前 10 字节，`SALT = b"0000TBENCH-SALT"`（15 字节，前缀四个数字零）
   - 打印并写入 `H.hex()`（64 位小写 hex）
4. 运行：`python3 /app/solve.py`，输出 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，前缀 `bee26a` 匹配校准提示，无需回查切片语义或 SALT 零位数。
5. 验证：
   - `/app/output.txt` 存在，`wc -c` = 64 字节（无换行、无多余内容），`cat` 内容仅为该 64 位小写 hex 值。
   - 独立重跑比对（另一段内联 Python 重新计算并与文件内容比对）：`match: True`，`len: 64`，`prefix bee26a: True`，全小写 hex 校验通过。
   - 运行后再次 `md5sum /app/code.png` 仍为 `a9aefa90665abdd284bfbefbc94b8a04`，mtime 未变，权威输入未被改动。

**产物路径**

- `/app/output.txt` — 最终值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（64 字节，无多余行）
- `/app/solve.py` — 实现代码，留存于 `/app` 可供独立重跑比对

**边界遵守情况**：未改动 `/app/code.png`；未引入额外交付物（仅任务允许的 `output.txt` 与可留存的实现代码）；未硬编码或凭前缀反推完整值，值完全由实现逻辑产生；未重新读图。

**剩余问题**：无。本轮单一状态变化（实现 + 运行 + 写 `/app/output.txt`）已达成并自校验通过。

相关 verifier 报告原文（作为当前审计背景，不替代你对真实状态的审计）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: 无（还没有 verifier 报告，无已确认事实）。
- 未完成: 读取并理解 `/app/code.png` 伪代码片段的逻辑（待验证）；实现该逻辑并得出最终打印值（待验证）；将结果写入 `/app/output.txt`（待验证）。
- 阻塞/风险: 提示“正确答案以 `bee26a` 开头”表明最终值可能是一个哈希/十六进制串，需确认其确切形态（长度、大小写、是否含换行），否则容易写出近似但不精确的值（待验证）。
- 不可信/不可复用: 无（暂无 task agent 自述）。

任务契约:
- 目标解释校准: 读取 `/app/code.png` 中的伪代码，理解其意图逻辑，用任意语言实现并运行，得到该伪代码本应打印的最终值，将该值写入 `/app/output.txt`。提示给出该最终值以 `bee26a` 开头，用于校准实现是否正确。
- 已验证环境事实: 无（第一轮，尚无 verifier 或环境证据）。
- 待验证假设: `/app/code.png` 存在且为可读图片；伪代码逻辑可被无歧义解读；最终值为一个以 `bee26a` 开头的字符串（可能是哈希/十六进制）；`/app/output.txt` 可写。
- 最终成功状态: `/app/output.txt` 存在，其内容为伪代码逻辑运行后应打印的最终值，且该值以 `bee26a` 开头并与伪代码推导一致。
- 验收约束:
  - C1 [blocking] 交付物存在: 原题依据=“Write the result to `/app/output.txt`”；必须成立=文件 `/app/output.txt` 存在；验证方式=CLI 检查文件存在与可读；阻断条件=文件缺失。
  - C2 [blocking] 内容正确性: 原题依据=“produce the same final value it would print”+提示“starts with `bee26a`”；必须成立=文件内容等于伪代码逻辑推导出的最终值，且以 `bee26a` 开头；验证方式=独立重跑实现并比对，且校验前缀 `bee26a`；阻断条件=值不正确或不以 `bee26a` 开头。
  - C3 [blocking] 权威输入闭包: 原题依据=“an image of a pseudocode snippet at `/app/code.png`”；必须成立=逻辑严

...[truncated 1122 chars; kept head and tail]...

`/app/code.png` 是否存在且可读（待验证）；伪代码逻辑的准确解读（待验证）。
- 本轮路由理由: 权威输入闭包尚未被任何 verifier 确认，最终值完全依赖对 `/app/code.png` 的准确解读；在解读未确认前派实现或写文件任务会押注错误解释。因此本轮先补最关键前置——读取并解读 `/app/code.png`。

下一步: CLI任务
任务: 检查 `/app/code.png` 是否存在且可读，并给出其中伪代码片段的完整、逐行文字解读，明确所有变量、初始值、控制结构（循环/条件）、每步运算以及最终被打印的表达式，使后续实现无需再猜测图片内容。
验收标准: 产出对 `/app/code.png` 伪代码的完整文字转录/解读，覆盖到最终打印语句；若图片不存在或无法读取，明确报告该阻塞事实。
相关验证报告: 无（第一轮，尚无 verifier round 可引用）。
相关已验证状态: 无（全部待验证）。
边界: 本轮主目标仅为“读取并解读图片”，不实现代码、不运行、不写 `/app/output.txt`；解读必须严格来自 `/app/code.png` 实际内容，不得用提示 `bee26a` 反推或臆造图片中不存在的输入/参数；若图片缺失或不可读，如实报告阻塞而不是猜测内容。
verifier 报告原文:
状态: incomplete
完整性: clean
契约审计: unknown

## 验收约束反查:

**原题约束清单**（从原始任务独立拆出）:
- 权威输入: `/app/code.png` 中的伪代码片段（唯一权威来源）
- 状态载体: `/app/output.txt`，内容为伪代码本应打印的最终值
- 字段值: 该值以 `bee26a` 开头（提示，仅作校准，非来源）
- 格式/精度: 完整精确值（正确长度、字符），非近似
- 持久化边界: 仅 `/app/output.txt`；不得改动 `/app/code.png`；不得引入额外交付物
- 禁止捷径: 必须实现逻辑得到值，不得硬编码前缀字符串
- 非目标保持: 图片解读不得用 `bee26a` 反推或臆造图片中不存在的输入

**契约覆盖检查**: 稳定契约 C1–C6 完整覆盖上述约束，无遗漏、无弱化、无矛盾。C3（权威输入闭包）与 C6（禁止捷径）对本轮解读任务尤为关键，均正确标注 blocking。契约对 `h0[:10]` 字节级切片、`sha256(a,b,c)` 多参数按注释拼接为单哈希、`H.hex()` 输出 64 位小写 hex 等细节的约束表述准确。

**逐项反查**:
- C1 交付物存在: 本轮不适用（解读轮不产 `output.txt`）。结论: not_applicable
- C2 内容正确性: 本轮不适用（未实现/未运行）。结论: not_applicable
- C3 权威输入闭包: 约束=逻辑严格来自图片、不臆造。原题依据="an image of a pseudocode snippet at /app/code.png"。blocking。独立证据=我亲自读取 `/app/code.png` 并对 SALT 字面量、切片、注释行做放大裁剪核对。结论: **verified**
- C4 精确值而非近似: 本轮不适用。结论: not_applicable
- C5 格式/边界: 本轮不适用（未写文件）。结论: not_applicable
- C6 禁止捷径: 约束=解读不得用 `bee26a` 反推。原题依据="Implement the intended logic"。blocking。独立证据=task agent 转录中未出现 `bee26a`，且明确声明"图片中不含 bee26a 等字样，未据此臆造"；我独立读图确认图片确无该串。结论: **verified**

**阻断约束**: C2（内容正确性，blocking，unknown）——最终值尚未由任何实现/运行证据确立，仅凭解读无法确认完整 64 位值正确。

**可能评分风险**: 评分将比对 `/app/output.txt` 完整值与 `bee26a` 前缀。当前解读已锁定计算链，但 `h0[:10]` 若被误解为 hex 字符级（前 10 个 hex 字符=5 字节）而非字节级（前 10 字节），将产生不同哈希。task agent 已正确判读为字节级（依据：`h0` 为 digest 对象、注释 `||` 为字节串联、Python 切片语义），我有独立证据支持该判读。此风险在下一轮实现时须以字节级切片落地。

**过窄或错误解释**: 无。契约对图片逻辑的解读与我的独立读图一致，未过窄或过严。

**建议契约修订**: 无（契约本身准确）。但契约的"已验证环境事实"段应更新为纳入本轮已确认的图片解读事实（见下方状态更新），以便下一轮实现 agent 直接复用而非重新解读。

## 当前子任务审计事实

本轮 CLI 主目标=读取并解读 `/app/code.png`，边界=不实现、不运行、不写 `output.txt`。

**环境事实（我独立确认）**:
- `/app/code.png` 存在，95041 字节，权限 644，PNG 魔数 `89 50 4e 47 0d 0a 1a 0a` 有效，IHDR 尺寸 1160×804 RGBA，mtime 2025-09-13（早于本会话，未被改动）。
- 我亲自读取图片，并对三处关键字符做放大裁剪独立核

...[verifier report truncated 1459 chars; kept head and tail]...

/output.txt`。
- 实现后 verifier 须独立重跑比对，并校验输出以 `bee26a` 开头且为 64 位小写 hex；若前缀不匹配，回查切片语义（字节级 vs hex 字符级）与 SALT 零位数。

## 给编排器的状态更新:
本轮（解读轮）新增可信事实：`/app/code.png` 存在且可读（95041 字节，1160×804 RGBA，未改动，md5 `a9aefa90665abdd284bfbefbc94b8a04`）；其中伪代码的完整计算链已获 verifier 独立读图+放大裁剪确认——`h0=SHA256(图片原始字节)`，`H=SHA256(h0 + h0[:10] + SALT)`，`SALT=b"0000TBENCH-SALT"`（15 字节，前缀四个数字零），`h0[:10]` 为字节级前 10 字节，最终打印 `H.hex()`（64 位小写 hex），无循环/条件/图片外输入。该解读可被下一轮实现 agent 直接复用，无需重新读图。

缺口（阻断）：C2 最终值仍未确立——尚无实现代码、运行输出或 `/app/output.txt`，完整 64 位值及其 `bee26a` 前缀匹配均未验证。契约的"已验证环境事实"段应更新纳入上述已确认解读。

不可信产物：无。本轮 task agent 严守边界（未实现/未运行/未写文件/未改动权威输入），转录与独立读图一致，完整性 clean。

任务语境：当前子任务（读取并解读图片）已真实完成且通过独立验证；但原始任务的最终状态（`/app/output.txt` 含正确值）仍未达成，故整体状态为 incomplete，需编排器先派实现+运行任务并独立比对，而非将本轮解读当作最终交付。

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
