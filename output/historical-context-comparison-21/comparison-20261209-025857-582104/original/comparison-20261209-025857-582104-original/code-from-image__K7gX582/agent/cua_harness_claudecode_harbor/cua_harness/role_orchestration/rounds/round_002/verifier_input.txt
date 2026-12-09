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
- 已完成（round_001）: `/app/code.png` 存在、可读、为合法 PNG（95041 字节），内容为 Python 风格伪代码；逻辑已独立复算确认 = 读取自身字节 → `h0=sha256(img)` → `H=sha256(h0 + h0[:10] + b"0000TBENCH-SALT")` → 打印 `H.hex()`；权威最终值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（64 位小写十六进制，前缀 `bee26a` 校验通过）；中间量 `h0 = f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`。
- 未完成（round_001）: `/app/output.txt` 尚未写入——C4（状态载体）与 C5（内容形态）的最终交付缺口，仍待完成。
- 阻塞/风险: 无已知阻塞；唯一待决细节为文件是否带尾随换行（round_001 建议纯值，按评分口径）。
- 不可信/不可复用: 无（round_001 完整性 clean，无伪造/作弊产物；task agent 报告重复两遍属输出冗余，不影响事实）。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 继承 round_001——忠实还原 `/app/code.png` 伪代码本应打印的最终值 `H.hex()` 并写入 `/app/output.txt`；hint `bee26a` 仅为正确性校验锚点，非逻辑来源、非抄写授权。本轮无新证据改变解释。
- 已验证环境事实（round_001）:
  1. `/app/code.png` 存在、可读、合法 PNG（95041 字节，root，2025-09-13）。
  2. 伪代码逻辑 = `H = sha256(sha256(img) + sha256(img)[:10] + b"0000TBENCH-SALT")`，打印 `H.hex()`。
  3. 权威最终值 = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（64 位小写十六进制，前缀 `bee26a` 通过）。
  4. 中间量 `h0 = f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`。
  5. `/app/output.txt` 当前不存在，无既有内容需保留。
- 待验证假设:
  1. `/app/output.txt` 写入后内容恰为上述权威值、前缀 `bee26a`、无多余内容（待验证）。
  2. 写入路径精确为 `/app/output.txt`（待验证）。
- 最终成功状态: `/app/output.txt` 存在，内容等于 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（仅该值本身），前缀 `bee26a`。
- 验收约束:
  - C1 [blocking] 权威输入: 原题依据="You're given an image ... at `/app/code.png`"; 必须成立=逻辑来源仅 `/app/code.png`; 验证方式=已读取并复算（round_001 满足）; 阻断条件=依据图片外来源推导逻辑。
  - C2 [blocking] 逻辑正确性: 原题依据="Implement the intended logic ... produce the same final value it would print"; 必须成立=最终值等于伪代码本应打印值; 验证方式=实现并运行、交叉核对（round_001 已复算确认）; 阻断条件=最终值与伪代码真实输出不一致。
  - C3 [blocking] 前缀校验: 原题依据="the correct answer starts with `bee26a`"; 必须成立=最终值以 `bee26a` 开头; 验证方式=检查 `/app/output.txt` 内容前缀; 阻断条件=前缀不符。
  - C4 [blocking] 状态载体: 原题依据="Write the result to `/app/output.txt`"; 必须成立=结果写入精确路径 `/app/output.txt`; 验证方式=读取该文件; 阻断条件=写到其它路径或文件名不符。
  - C5 [blocking] 内容形态: 原题依据="produce the same final value it would print"; 必须成立=文件内容仅为该 64 位值本身，不含解释/代码/注释; 验证方式=检查文件内容恰为目标值; 阻断条件=混入非目标内容。
  - C6 [blocking] 禁止捷径: 原题依据="Implement the intended logic"; 必须成立=不得仅凭 `bee26a` 前缀构造/猜测完整答案; 验证方式=需有实现并运行证据（round_001 已提供复算证据）; 阻断条件=答案未经逻辑实现而凭空给出。
- 状态载体: `/app/output.txt`（最终值文本文件）。
- 权威输入闭包: `/app/code.png`（唯一逻辑来源）+ hint 前缀 `bee26a`（校验锚点，非逻辑来源）。
- 状态产生流程: 读取图片 → 理解伪代码 → 实现并运行得到最终值 → 以 `bee26a` 前缀交叉校验 → 写入 `/app/output.txt`（前四步 round_001 已完成，本轮执行最后一步）。
- 提交/持久化边界: 仅产出 `/app/output.txt`；不要求保留中间实现文件。
- 候选选择与污染边界: 最终值唯一、由伪代码确定（round_001 已锁定）；不得引入图片外逻辑假设；hint 仅校验、不反向构造。
- 可接受证据: `/app/output.txt` 存在；内容等于 round_001 复算值；前缀 `bee26a`；无多余内容。
- 不可接受捷径: 不读图猜答案；仅凭 `bee26a` 拼凑完整值；把解释/代码写入 `output.txt`；写到错误路径。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成（round_001）: `/app/code.png` 存在、可读、为合法 PNG（95041 字节），内容为 Python 风格伪代码；逻辑已独立复算确认 = 读取自身字节 → `h0=sha256(img)` → `H=sha256(h0 + h0[:10] + b"0000TBENCH-SALT")` → 打印 `H.hex()`；权威最终值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（64 位小写十六进制，前缀 `bee26a` 校验通过）；中间量 `h0 = f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`。
- 未完成（round_001）: `/app/output.txt` 尚未写入——C4（状态载体）与 C5（内容形态）的最终交付缺口，仍待完成。
- 阻塞/风险: 无已知阻塞；唯一待决细节为文件是否带尾随换行（round_001 建议纯值，按评分口径）。
- 不可信/不可复用: 无（round_001 完整性 clean，无伪造/作弊产物；task agent 报告重复两遍属输出冗余，不影响事实）。

任务契约:
- 目标解释校准: 继承 round_001——忠实还原 `/app/code.png` 伪代码本应打印的最终值 `H.hex()` 并写入 `/app/output.txt`；hint `bee26a` 仅为正确性校验锚点，非逻辑来源、非抄写授权。本轮无新证据改变解释。
- 已验证环境事实（round_001）:
  1. `/app/code.png` 存在、可读、合法 PNG（95041 字节，root，2025-09-13）。
  2. 伪代码逻辑 = `H = sha256(sha256(img) + sha256(img)[:10] + b"0000TBENCH-SALT")`，打印 `H.hex()`。
  3. 权威最终值 = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（64 位小写十六进制，前缀 `bee26a` 通过）。
  4. 中间量 `h0 = f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`。
  5. `/app/output.txt` 当前不存在，无既有内容需保留。
- 待验证假设:
  1. `/app/output.txt` 写入后内容恰为上述权威值、前缀 `bee26a`、无多余内容（待验证）。
  2. 写入路径精确为 `/app/output.txt`（待验证）。
- 最终成功状态: `/app/output.txt` 存在，内容等于 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（仅该值本身），前缀 `bee26a`。
- 验收约束:
  - C1 [blocking] 权威输入: 原题依据="You're given an image ... at `/app/code.png`"; 必须成立=逻辑来源仅 `/app/code.png`; 验证方式=已读取并复算（round_001 满足）; 阻断条件=依据图片外来源推导逻辑。
  - C2 [blocking] 逻辑正确性: 原题依据="Implement the intended logic ... produce the same final value it would print"; 必须成立=最终值等于伪代码本应打印值; 验证方式=实现并运行、交叉核对（round_001 已复算确认）; 阻断条件=最终值与伪代码真实输出不一致。
  - C3 [blocking] 前缀校验: 原题依据="the correct answer starts with `bee26a`"; 必须成立=最终值以 `bee26a` 开头; 验证方式=检查 `/app/output.txt` 内容前缀; 阻断条件=前缀不符。
  - C4 [blocking] 状态载体: 原题依据="Write the result to `/app/output.txt`"; 必须成立=结果写入精确路径 `/app/output.txt`; 验证方式=读取该文件; 阻断条件=写到其它路径或文件名不符。
  - C5 [blocking] 内容形态: 原题依据="produce the same final value it would print"; 必须成立=文件内容仅为该 64 位值本身，不含解释/代码/注释; 验证方式=检查文件内容恰为目标值; 阻断条件=混入非目标内容。
  - C6 [blocking] 禁止捷径: 原题依据="Implement the intended logic"; 必须成立=不得仅凭 `bee26a` 前缀构造/猜测完整答案; 验证方式=需有实现并运行证据（round_001 已提供复算证据）; 阻断条件=答案未经逻辑实现而凭空给出。
- 状态载体: `/app/output.txt`（最终值文本文件）。
- 权威输入闭包: `/app/code.png`（唯一逻辑来源）+ hint 前缀 `bee26a`（校验锚点，非逻辑来源）。
- 状态产生流程: 读取图片 → 理解伪代码 → 实现并运行得到最终值 → 以 `bee26a` 前缀交叉校验 → 写入 `/app/output.txt`（前四步 round_001 已完成，本轮执行最后一步）。
- 提交/持久化边界: 仅产出 `/app/output.txt`；不要求保留中间实现文件。
- 候选选择与污染边界: 最终值唯一、由伪代码确定（round_001 已锁定）；不得引入图片外逻辑假设；hint 仅校验、不反向构造。
- 可接受证据: `/app/output.txt` 存在；内容等于 round_001 复算值；前缀 `bee26a`；无多余内容。
- 不可接受捷径: 不读图猜答案；仅凭 `bee26a` 拼凑完整值；把解释/代码写入 `output.txt`；写到错误路径。

依赖判断:
- 目标状态: `/app/output.txt` 存在且内容恰为 round_001 已复算确认的权威值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（仅该值本身、前缀 `bee26a`、无多余内容），即完成 C4/C5 最终交付。
- 状态创建者: CLI。
- 已满足前置: 权威输入已读取并复算（round_001）；伪代码逻辑已确认（round_001）；权威最终值已锁定且前缀校验通过（round_001）；`/app/output.txt` 当前不存在、无既有内容需保留（round_001）。
- 未满足前置: 无（所有前置均已被 round_001 verifier 确认）。
- 本轮路由理由: 唯一剩余缺口是 C4/C5 的交付写入，其全部前置（逻辑、权威值、前缀、路径可写性）已由 round_001 独立复算确认，故本轮派 CLI 交付任务把已确认的权威值写入精确路径，随后由 verifier 只读复核。

下一步: CLI任务
任务: 将 round_001 已复算确认的权威最终值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe` 写入精确路径 `/app/output.txt`，文件内容仅为该 64 位值本身（建议纯值、不含解释/代码/注释）。本轮只做写入这一交付动作，不重新推导逻辑。
验收标准: `/app/output.txt` 存在；内容恰为 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`；前缀为 `bee26a`；无多余内容。
相关验证报告: round_001（该轮已独立复算锁定权威值与前缀，并确认 `/app/output.txt` 当前不存在、无既有内容需保留，是本轮写入的唯一依据）。
相关已验证状态: 权威最终值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（round_001）；`/app/output.txt` 当前不存在（round_001）。
边界: 主目标仅为把已确认值写入 `/app/output.txt`；不得重新推导或改动逻辑、不得依据 `bee26a` 前缀反向构造/修改完整值；写入路径必须精确为 `/app/output.txt`；文件内容不得混入解释、代码或注释；不得改动 `/app/code.png` 或引入其它任务产物。

task agent 的自然语言输出:
Confirmed `/app/output.txt` does not exist and `/app` contains only `code.png`. Writing the value now.

写入完成并已验证。

**真实执行过程:**
1. 先检查了 `/app` 状态:`ls -la /app/output.txt` 确认该文件当前不存在,`/app` 目录下仅有 `code.png`(与 round_001 已验证状态一致,无既有内容需保留)。
2. 用 Write 工具将权威最终值写入精确路径 `/app/output.txt`,内容为纯值本身,不含任何解释、代码或注释,也不含末尾换行符。

**验证证据:**
- 内容恰为 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`
- `wc -l -c` 显示 64 字节、0 换行(纯值,无多余内容)
- `od -c` 逐字节确认 64 个字符,结尾无换行
- 前 6 字节为 `bee26a`(前缀正确)
- 字符串全等比较返回 `MATCH`

**当前状态 / 产物路径:** `/app/output.txt` 已存在,内容恰为 64 位权威值,满足全部验收标准。

**边界遵守:** 本轮仅执行写入这一交付动作,未重新推导逻辑,未依据 `bee26a` 前缀反向构造值,未改动 `/app/code.png`,未引入其它产物。

无剩余问题。

写入完成并已验证。

**真实执行过程:**
1. 先检查了 `/app` 状态:`ls -la /app/output.txt` 确认该文件当前不存在,`/app` 目录下仅有 `code.png`(与 round_001 已验证状态一致,无既有内容需保留)。
2. 用 Write 工具将权威最终值写入精确路径 `/app/output.txt`,内容为纯值本身,不含任何解释、代码或注释,也不含末尾换行符。

**验证证据:**
- 内容恰为 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`
- `wc -l -c` 显示 64 字节、0 换行(纯值,无多余内容)
- `od -c` 逐字节确认 64 个字符,结尾无换行
- 前 6 字节为 `bee26a`(前缀正确)
- 字符串全等比较返回 `MATCH`

**当前状态 / 产物路径:** `/app/output.txt` 已存在,内容恰为 64 位权威值,满足全部验收标准。

**边界遵守:** 本轮仅执行写入这一交付动作,未重新推导逻辑,未依据 `bee26a` 前缀反向构造值,未改动 `/app/code.png`,未引入其它产物。

无剩余问题。

相关 verifier 报告原文（作为当前审计背景，不替代你对真实状态的审计）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: 无（尚无 verifier 证据）。
- 未完成: 读取并理解 `/app/code.png` 中伪代码的真实逻辑；实现该逻辑；将最终值写入 `/app/output.txt`。全部待验证。
- 阻塞/风险: 无已知阻塞；关键未知是伪代码图片的内容与最终输出值形态（字符串/数字），待验证。
- 不可信/不可复用: 无（第一轮，无历史产物）。

任务契约:
- 目标解释校准: 原始任务要求“实现 `/app/code.png` 中伪代码片段的本意逻辑，并产生它本应打印的最终值”，把该最终值写入 `/app/output.txt`。核心是忠实还原伪代码计算出的最终值，而非改写算法或猜测答案；语言不限。提示“正确答案以 `bee26a` 开头”是正确性校验锚点，不是允许直接抄写答案的授权。
- 已验证环境事实: 无（尚无 verifier 或真实环境证据）。
- 待验证假设:
  1. `/app/code.png` 存在且可读（待验证）。
  2. 图中是一段可确定最终输出值的伪代码（待验证）。
  3. 最终值是一个以 `bee26a` 开头的字符串（由 hint 推出，待验证）。
  4. `/app/output.txt` 可写、且当前不存在需保留的既有内容（待验证）。
- 最终成功状态: `/app/output.txt` 存在，其内容等于按 `/app/code.png` 伪代码逻辑计算出的最终值，且该值以 `bee26a` 开头。
- 验收约束:
  - C1 [blocking] 权威输入: 原题依据=“You're given an image ... at `/app/code.png`”; 必须成立=逻辑来源只能是 `/app/code.png` 的内容; 验证方式=读取该图片并据此推导; 阻断条件=未读取图片、或依据图片之外的来源推导逻辑。
  - C2 [blocking] 逻辑正确性: 原题依据=“Implement the intended logic ... and produce the same final value it would print”; 必须成立=最终值等于伪代码本应打印的值; 验证方式=实现并运行该逻辑，交叉核对; 阻断条件=最终值与伪代码真实输出不一致。
  - C3 [blocking] 前缀校验: 原题依据=“the correct answer starts

...[truncated 1147 chars; kept head and tail]...

认；伪代码内容与最终值形态未知；`/app/output.txt` 当前状态未知。
- 本轮路由理由: 权威输入（图片）尚未被任何 verifier 确认，属于最关键的未满足前置；在读取并理解图片之前，实现逻辑与写入最终文件都缺乏可靠依据，故本轮只推进“读取并解析 `/app/code.png`”这一前置，不直接派最终交付任务。

下一步: CLI任务
任务: 确认 `/app/code.png` 存在且可读，读取并解析该图片中的伪代码片段，转述其逻辑，并判断该伪代码本应打印的最终值（其形态、大致长度，以及是否以 `bee26a` 开头）。本轮只做读取与理解，不实现、不写 `/app/output.txt`。
验收标准: 明确报告 `/app/code.png` 是否存在/可读；给出伪代码逻辑的转述；给出对最终输出值的形态判断与 `bee26a` 前缀的核对结论。
相关验证报告: 无（第一轮，尚无 verifier round 可引用）。
相关已验证状态: 无（全部待验证）。
边界: 主目标仅为读取并理解 `/app/code.png` 这一权威输入；不得依据 hint 前缀反推或构造答案；不得在本轮实现逻辑或写入 `/app/output.txt`；证据来源必须是该图片本身，图片不可读时如实报告阻塞。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: aligned

审计事实与证据（全部为 verifier 只读独立复算，非采信 task agent 自述）:

1. `/app/code.png` 存在、可读、为合法 PNG。`ls -la` 显示 95041 字节、root 所有、2025-09-13；`od` 确认魔数 `89 50 4e 47 0d 0a 1a 0a ... IHDR`。与 task agent 报告一致。

2. 我亲自用 Read 工具读取该图片，图片内容确为 Python 风格伪代码，与 task agent 转述逐行吻合：
   - `SALT = b"0000TBENCH-SALT"`
   - `img_bytes = read_file_bytes("/app/code.png")`
   - `h0 = sha256(img_bytes)`
   - 注释 `# sha256(h0 || h0[:10] || SALT)`
   - `H = sha256(h0, h0[:10], SALT)`
   - `print(H.hex())` / `return`
   关键歧义点（`sha256(a,b,c)` 三参数语义）已由图片中的注释行显式消解为“按序拼接后再 sha256”，task agent 未臆造、未偏离图片。

3. 独立复算（Python，逻辑来源仅图片）：
   - `h0 = sha256(code.png 字节)` = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（与 `sha256sum` 输出一致）
   - `H = sha256(h0 + h0[:10] + b"0000TBENCH-SALT")` = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`
   - 长度 64，小写十六进制，前缀 `bee26a` = True。
   与 task agent 给出的完整值逐字符一致，且与 hint 前缀 `bee26a` 交叉校验通过。

4. 本轮边界遵守：`/app/output.txt` 经 `ls`/`cat` 确认**不存在**（No such file or directory），说明 task agent 本轮未越界写入交付文件；`/app` 下除 `code.png` 与 harness 目录外无新增任务产物。本轮只做读取与理解，符合子任务合同。

5. 完整性：无伪造/作弊/不可信产物，无需删除项。task agent 报告重复贴了两遍（同一内容），属输出冗余，不影响事实正确性，非完整性违规。

权威输入闭包 / 状态载体 / 状态产生流程 / 提交边界 / 候选污染 审计:
- 权威输入闭包：本轮逻辑来源仅为 `/app/code.png`，hint 仅用于前缀交叉校验，未被反向构造答案。合规。
- 状态载体：`/app/output.txt` 本轮不适用（按边界不应创建），当前不存在，无既有内容需保留。
- 状态产生流程：读取图片→理解→（本轮止于）形态与前缀核对，未进入实现/写入阶段，符合本轮路由。
- 提交/持久化边界：本轮未产生交付文件，合规。
- 候选污染：最终值由伪代码唯一确定，无图片外逻辑假设引入。

验收约束反查:
- 原题约束清单（从原始任务独立重建）：
  (a) 状态载体=精确路径 `/app/output.txt`；(b) 权威输入=仅 `/app/code.png` 图片内容；(c) 候选选择=最终值唯一、由伪代码确定；(d) 字段值=伪代码本应打印的 `H.hex()`；(e) 格式=64 位小写十六进制、无多余内容；(f) 保存边界=仅产出 output.txt；(g) 非目标保持=不读图不猜、不引入图外假设；(h) 禁止捷径=不得仅凭 `bee26a` 拼凑完整值，须有实现运行证据；(i) hint `bee26a` 仅为校验锚点。

...[verifier report truncated 1103 chars; kept head and tail]...

`/app/code.png` 存在、可读、合法 PNG（95041 字节），内容为 Python 风格伪代码，逻辑=读取自身字节→`h0=sha256(img)`→`H=sha256(h0 + h0[:10] + b"0000TBENCH-SALT")`→打印 `H.hex()`。
  2. 权威最终值（由图片逻辑独立复算得出，且与 hint 前缀一致）：`bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（64 位小写十六进制，前缀 `bee26a` 校验通过）。
  3. 中间量 `h0 = f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（与 `sha256sum /app/code.png` 一致）。
- 当前仍可信的中间状态：`/app/output.txt` 不存在（本轮边界正确，未越界写入）；`/app` 无多余任务产物。
- 不可信/已删除产物：无。
- 缺口（供后续轮次）：`/app/output.txt` 尚未写入，C4/C5 的最终交付仍待完成。
- 下一步建议：派 CLI 交付任务，将上述权威值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe` 写入精确路径 `/app/output.txt`（内容仅为该值本身，不含解释/代码；是否带尾随换行按评分口径，建议纯值），随后由 verifier 只读复核文件存在、内容等于复算值且前缀为 `bee26a`。本轮“读取并理解图片”子任务已真实完成且保持边界，无需重做。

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
