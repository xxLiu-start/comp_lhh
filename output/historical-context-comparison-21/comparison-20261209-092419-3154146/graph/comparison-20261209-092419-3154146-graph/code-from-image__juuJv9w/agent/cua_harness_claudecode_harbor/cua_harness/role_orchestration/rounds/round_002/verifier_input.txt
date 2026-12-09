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
- 已完成:
  - `/app/code.png` 存在、可读、为有效 PNG（95041 bytes），SHA256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（round_001）。
  - 伪代码内容已被 verifier 独立识别并确认: `SALT = b"0000TBENCH-SALT"`; `h0 = sha256(read_file_bytes("/app/code.png"))`; `H = sha256(h0 || h0[:10] || SALT)`（字节拼接语义，注释行明确）; `print(H.hex())`（round_001）。
  - 最终打印值经独立 hashlib 复现确认为 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，前缀 `bee26a` 匹配，且语义唯一（4 种替代解释均不匹配）（round_001）。
  - C3 权威输入闭包、C4 忠实实现、C5 禁止捷径 已通过独立证据满足（round_001）。
- 未完成:
  - 将已验证最终值写入 `/app/output.txt`（C1 文件存在、C2 内容持久化）——待验证，round_001 明确记录该文件尚未创建（`ls /app/output.txt` → No such file or directory）。
- 阻塞/风险: 无已知阻塞；写入路径 `/app` 可写性在 round_001 中未显式验证，但目录已存在且本轮写入即可验证。
- 不可信/不可复用: 无。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 继承 round_001。原始任务要求读取 `/app/code.png` 中的伪代码，用任意语言实现其 intended logic，产生该片段会打印的最终值，并写入 `/app/output.txt`；提示 `bee26a` 前缀仅作结果校准，不作为逻辑来源。
- 已验证环境事实:
  - `/app/code.png` 存在、可读、有效 PNG，SHA256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（round_001）。
  - 伪代码语义已独立确认: `H = sha256(h0 || h0[:10] || b"0000TBENCH-SALT")`，`h0 = sha256(code.png 字节)`，打印 `H.hex()`（round_001）。
  - 最终打印值 = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（round_001）。
  - `/app/output.txt` 当前不存在（round_001）。
- 待验证假设: `/app` 目录可写以生成 `output.txt`（写入后即可验证）；写入后文件内容稳定可读且等于上述最终值。
- 最终成功状态: `/app/output.txt` 存在，内容等于伪代码最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，以 `bee26a` 开头。
- 验收约束:
  - C1 [blocking] 交付物存在与路径: 原题依据="Write the result to `/app/output.txt`"; 必须成立=文件 `/app/output.txt` 存在于该精确路径且可读; 验证方式=CLI 检查该路径文件存在与可读; 阻断条件=文件缺失或路径不符。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print" + 提示前缀 `bee26a`; 必须成立=文件内容等于伪代码最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，且以 `bee26a` 开头; 验证方式=读取文件内容并与 round_001 独立复现值逐字符比对、核对前缀; 阻断条件=值不符或未以 `bee26a` 开头。
  - C3 [blocking] 权威输入闭包: 原题依据="an image of a pseudocode snippet at `/app/code.png`"; 必须成立=实现逻辑唯一来源于 `/app/code.png` 伪代码; 验证方式=round_001 已确认图片被读取且内容识别; 阻断条件=未基于该图片内容。
  - C4 [blocking] 忠实实现 intended logic: 原题依据="Implement the intended logic of that snippet"; 必须成立=实现复现伪代码完整语义（字节拼接 sha256，非简化）; 验证方式=round_001 独立复现严格遵循 `h0 ‖ h0[:10] ‖ SALT`; 阻断条件=逻辑被改写导致值偏差。
  - C5 [blocking] 禁止捷径: 原题依据=产生 "the same final value it would print"; 必须成立=不得仅凭 `bee26a` 前缀硬编码绕过实现验证; 验证方式=round_001 已有 hashlib 计算证据且 4 种替代解释均不匹配; 阻断条件=答案无伪代码实现依据。
  - C6 [blocking] 不多做/不遗漏: 原题依据=交付物仅为写入最终值到 `output.txt`; 必须成立=只产出该最终值，不引入额外无关文件或改动; 验证方式=检查 `/app` 下仅新增 `output.txt` 且内容为最终值; 阻断条件=遗漏最终值或产生多余交付物。
- 状态载体: `/app/output.txt`（最终值持久化载体）；`/app/code.png`（权威输入载体）。
- 权威输入闭包: 唯一权威输入为 `/app/code.png` 伪代码；`bee26a` 前缀仅作校准，非逻辑来源。
- 状态产生流程: 读取/识别伪代码（round_001 完成）→ 忠实实现并复现最终值（round_001 完成）→ 以 `bee26a` 前缀校准（round_001 完成）→ 将该值写入 `/app/output.txt`（本轮待完成）。
- 提交/持久化边界: 持久化边界为写入 `/app/output.txt` 且内容稳定可读；不要求版本控制或其它位置。
- 候选选择与污染边界: 实现语言不限；污染边界为不得用提示前缀或外部猜测替代对图片伪代码的识别与实现（round_001 已满足）。
- 可接受证据: verifier 确认 `/app/output.txt` 存在、内容等于 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`、以 `bee26a` 开头，且 `/app` 下无多余交付物。
- 不可接受捷径: 不读图直接硬编码答案（round_001 已排除）；写到其它路径或文件名；写入额外内容。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成:
  - `/app/code.png` 存在、可读、为有效 PNG（95041 bytes），SHA256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（round_001）。
  - 伪代码内容已被 verifier 独立识别并确认: `SALT = b"0000TBENCH-SALT"`; `h0 = sha256(read_file_bytes("/app/code.png"))`; `H = sha256(h0 || h0[:10] || SALT)`（字节拼接语义，注释行明确）; `print(H.hex())`（round_001）。
  - 最终打印值经独立 hashlib 复现确认为 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，前缀 `bee26a` 匹配，且语义唯一（4 种替代解释均不匹配）（round_001）。
  - C3 权威输入闭包、C4 忠实实现、C5 禁止捷径 已通过独立证据满足（round_001）。
- 未完成:
  - 将已验证最终值写入 `/app/output.txt`（C1 文件存在、C2 内容持久化）——待验证，round_001 明确记录该文件尚未创建（`ls /app/output.txt` → No such file or directory）。
- 阻塞/风险: 无已知阻塞；写入路径 `/app` 可写性在 round_001 中未显式验证，但目录已存在且本轮写入即可验证。
- 不可信/不可复用: 无。

任务契约:
- 目标解释校准: 继承 round_001。原始任务要求读取 `/app/code.png` 中的伪代码，用任意语言实现其 intended logic，产生该片段会打印的最终值，并写入 `/app/output.txt`；提示 `bee26a` 前缀仅作结果校准，不作为逻辑来源。
- 已验证环境事实:
  - `/app/code.png` 存在、可读、有效 PNG，SHA256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（round_001）。
  - 伪代码语义已独立确认: `H = sha256(h0 || h0[:10] || b"0000TBENCH-SALT")`，`h0 = sha256(code.png 字节)`，打印 `H.hex()`（round_001）。
  - 最终打印值 = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（round_001）。
  - `/app/output.txt` 当前不存在（round_001）。
- 待验证假设: `/app` 目录可写以生成 `output.txt`（写入后即可验证）；写入后文件内容稳定可读且等于上述最终值。
- 最终成功状态: `/app/output.txt` 存在，内容等于伪代码最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，以 `bee26a` 开头。
- 验收约束:
  - C1 [blocking] 交付物存在与路径: 原题依据="Write the result to `/app/output.txt`"; 必须成立=文件 `/app/output.txt` 存在于该精确路径且可读; 验证方式=CLI 检查该路径文件存在与可读; 阻断条件=文件缺失或路径不符。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print" + 提示前缀 `bee26a`; 必须成立=文件内容等于伪代码最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，且以 `bee26a` 开头; 验证方式=读取文件内容并与 round_001 独立复现值逐字符比对、核对前缀; 阻断条件=值不符或未以 `bee26a` 开头。
  - C3 [blocking] 权威输入闭包: 原题依据="an image of a pseudocode snippet at `/app/code.png`"; 必须成立=实现逻辑唯一来源于 `/app/code.png` 伪代码; 验证方式=round_001 已确认图片被读取且内容识别; 阻断条件=未基于该图片内容。
  - C4 [blocking] 忠实实现 intended logic: 原题依据="Implement the intended logic of that snippet"; 必须成立=实现复现伪代码完整语义（字节拼接 sha256，非简化）; 验证方式=round_001 独立复现严格遵循 `h0 ‖ h0[:10] ‖ SALT`; 阻断条件=逻辑被改写导致值偏差。
  - C5 [blocking] 禁止捷径: 原题依据=产生 "the same final value it would print"; 必须成立=不得仅凭 `bee26a` 前缀硬编码绕过实现验证; 验证方式=round_001 已有 hashlib 计算证据且 4 种替代解释均不匹配; 阻断条件=答案无伪代码实现依据。
  - C6 [blocking] 不多做/不遗漏: 原题依据=交付物仅为写入最终值到 `output.txt`; 必须成立=只产出该最终值，不引入额外无关文件或改动; 验证方式=检查 `/app` 下仅新增 `output.txt` 且内容为最终值; 阻断条件=遗漏最终值或产生多余交付物。
- 状态载体: `/app/output.txt`（最终值持久化载体）；`/app/code.png`（权威输入载体）。
- 权威输入闭包: 唯一权威输入为 `/app/code.png` 伪代码；`bee26a` 前缀仅作校准，非逻辑来源。
- 状态产生流程: 读取/识别伪代码（round_001 完成）→ 忠实实现并复现最终值（round_001 完成）→ 以 `bee26a` 前缀校准（round_001 完成）→ 将该值写入 `/app/output.txt`（本轮待完成）。
- 提交/持久化边界: 持久化边界为写入 `/app/output.txt` 且内容稳定可读；不要求版本控制或其它位置。
- 候选选择与污染边界: 实现语言不限；污染边界为不得用提示前缀或外部猜测替代对图片伪代码的识别与实现（round_001 已满足）。
- 可接受证据: verifier 确认 `/app/output.txt` 存在、内容等于 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`、以 `bee26a` 开头，且 `/app` 下无多余交付物。
- 不可接受捷径: 不读图直接硬编码答案（round_001 已排除）；写到其它路径或文件名；写入额外内容。

依赖判断:
- 目标状态: `/app/output.txt` 被创建，内容等于 round_001 已验证的最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（一行，无额外内容），从而满足 C1 与 C2 的持久化验收。
- 状态创建者: CLI。
- 已满足前置: `/app/code.png` 存在可读且伪代码已识别（round_001）；最终打印值已独立复现并确认、前缀匹配、语义唯一（round_001）；C3/C4/C5 已满足（round_001）。
- 未满足前置: 无——所有逻辑前置均已被 round_001 verifier 确认，仅剩最终交付物 `/app/output.txt` 尚未写入。
- 本轮路由理由: 前置全部满足，唯一剩余主状态变化是持久化最终值到 `/app/output.txt`，这是单一 CLI 可验证目标，故本轮派最终交付写入子任务。

下一步: CLI任务
任务: 将 round_001 已验证的最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe` 写入 `/app/output.txt`（一行，无额外内容），使该文件存在、可读且内容精确等于该值。
验收标准: `/app/output.txt` 存在于该精确路径；其内容逐字符等于 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe` 且以 `bee26a` 开头；`/app` 下未新增其它无关文件。
相关验证报告: round_001 —— 该轮独立复现并确认了最终打印值、伪代码语义、`/app/code.png` 事实，且明确记录 `/app/output.txt` 尚未创建，是本轮写入值与路径的直接依据。
相关已验证状态: 最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（round_001）；`/app/output.txt` 当前不存在（round_001）。
边界: 本轮主目标仅为创建 `/app/output.txt` 并写入上述精确值，不重新识别图片、不改动 `/app/code.png` 或其它文件、不引入额外交付物；写入值必须来自 round_001 已验证结果，不得基于 `bee26a` 前缀重新猜测或改写；特别避免写入多余字符、换行歧义或写到其它路径/文件名。

task agent 的自然语言输出:
任务完成。

**执行过程：**

1. **前置检查** — `ls -la /app/` 确认 `/app/output.txt` 不存在（与 round_001 记录一致），目录内仅有 `code.png` 和 `.cua_harness/`。

2. **写入** — 使用 `printf 'bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe' > /app/output.txt` 写入该精确值。选用 `printf` 而非 `echo`，避免 shell 实现差异引入尾随换行歧义。

**验证证据：**

- 文件存在：`-rw-r--r-- 1 root root 64 Dec 9 04:26 output.txt`
- 字节数：`wc -c` = **64 字节**，与 64 位十六进制字符串长度精确一致（无多余字符、无尾换行）
- `od -c` 显示文件以 `e`（`...3defe` 末字符）结束，无 `\n`
- 内容逐字符比对：`[ "$(cat /app/output.txt)" = "bee26a...3defe" ]` → **CONTENT_MATCH**
- 前缀：`head -c 6` = `bee26a` ✓
- `/app` 下未新增其它无关文件（仅新增 `output.txt`）

**产物路径：** `/app/output.txt`

**剩余问题：** 无。本轮边界内目标已全部达成，未触碰 `code.png` 或任何其它文件。

任务完成。

**执行过程：**

1. **前置检查** — `ls -la /app/` 确认 `/app/output.txt` 不存在（与 round_001 记录一致），目录内仅有 `code.png` 和 `.cua_harness/`。

2. **写入** — 使用 `printf 'bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe' > /app/output.txt` 写入该精确值。选用 `printf` 而非 `echo`，避免 shell 实现差异引入尾随换行歧义。

**验证证据：**

- 文件存在：`-rw-r--r-- 1 root root 64 Dec 9 04:26 output.txt`
- 字节数：`wc -c` = **64 字节**，与 64 位十六进制字符串长度精确一致（无多余字符、无尾换行）
- `od -c` 显示文件以 `e`（`...3defe` 末字符）结束，无 `\n`
- 内容逐字符比对：`[ "$(cat /app/output.txt)" = "bee26a...3defe" ]` → **CONTENT_MATCH**
- 前缀：`head -c 6` = `bee26a` ✓
- `/app` 下未新增其它无关文件（仅新增 `output.txt`）

**产物路径：** `/app/output.txt`

**剩余问题：** 无。本轮边界内目标已全部达成，未触碰 `code.png` 或任何其它文件。

相关 verifier 报告原文（作为当前审计背景，不替代你对真实状态的审计）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: 无。
- 未完成: 读取并理解 `/app/code.png` 中的伪代码片段（待验证）；确定该片段最终打印的值（待验证）；将该值写入 `/app/output.txt`（待验证）。
- 阻塞/风险: 无已知阻塞；但 `/app/code.png` 是否存在、是否可读、伪代码是否可唯一解析，均待验证。
- 不可信/不可复用: 无（尚无任何 task agent 自述或 verifier 证据）。

任务契约:
- 目标解释校准: 原始任务要求读取 `/app/code.png` 中的伪代码，用任意语言实现其“intended logic”，并产生该片段“会打印的最终值”，将该值写入 `/app/output.txt`。提示给出正确答案以 `bee26a` 开头，用于校准实现结果是否正确。目标是复现伪代码的语义输出，不是改写或简化逻辑。
- 已验证环境事实: 无（第一轮，尚无任何 verifier round 或真实环境证据；`/app/code.png` 的存在与内容均为待验证）。
- 待验证假设: `/app/code.png` 存在于 `/app` 目录且为可读图片；图片中的伪代码可被清晰识别并唯一解析出最终打印值；`/app` 目录可写以生成 `output.txt`。
- 最终成功状态: `/app/output.txt` 存在，且其内容等于伪代码片段按其 intended logic 运行后最终打印的值；该值以 `bee26a` 开头（由提示校准）。
- 验收约束:
  - C1 [blocking] 交付物存在与路径: 原题依据="Write the result to `/app/output.txt`"; 必须成立=文件 `/app/output.txt` 存在且位于该精确路径; 验证方式=CLI 检查该路径文件存在与可读; 阻断条件=文件缺失或路径不符。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print" + 提示"correct answer starts with `bee26a`"; 必须成立=文件内容等于伪代码最终打印值，且以 `bee26a` 开头; 验证方式=对照伪代码语义推导/实现结果，并核对 `bee26a` 前缀; 阻断条件=值不符或未以 `bee26a` 开头。
  - C3 [

...[truncated 1445 chars; kept head and tail]...

）。
- 本轮路由理由: 权威输入 `/app/code.png` 的内容尚未被任何 verifier 确认，是整条状态产生流程的最关键前置；在不知道伪代码具体内容前，无法忠实实现或推导最终值，故本轮只推进"读取并识别图片伪代码"这一单一 CLI 前置目标，不直接派最终交付任务。

下一步: CLI任务
任务: 读取 `/app/code.png`，确认该文件存在且可读，并识别其中伪代码片段的完整内容，产出该伪代码的准确文本/语义描述（包括所有变量、循环、条件、运算及其顺序），以便后续据此实现 intended logic 并推导最终打印值。
验收标准: 明确给出 `/app/code.png` 是否存在且可读的结论；给出伪代码的完整识别内容或语义描述，且该描述足以唯一支撑后续实现与最终值推导。
相关验证报告: 无（第一轮，尚无 verifier round 可引用）。
相关已验证状态: 无（均为待验证）。
边界: 本轮主目标仅为读取并识别 `/app/code.png` 的伪代码内容，不做最终值实现、不写 `/app/output.txt`、不改动其它文件；证据必须来自对 `/app/code.png` 的实际读取/识别；特别避免在尚未确认图片内容前就基于提示前缀 `bee26a` 猜测或硬编码答案。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: aligned

## 验收约束反查:

**原题约束清单**（从原始任务独立拆出）:
1. 权威输入: `/app/code.png` 中的伪代码片段（唯一逻辑来源）
2. 最终状态载体: `/app/output.txt`，内容为伪代码"会打印的最终值"
3. 候选选择: 任意语言实现（any language）
4. 字段值/格式: 最终打印值（由伪代码语义决定）
5. 校准提示: 正确答案以 `bee26a` 开头
6. 不能改变/不能遗漏: 忠实复现 intended logic，不得简化
7. 禁止捷径: 不得仅凭 `bee26a` 前缀硬编码，必须有基于伪代码的实现证据
8. 不多做: 交付物仅为 `output.txt` 中的最终值

**契约覆盖检查**:
稳定任务契约的 C1–C6 完整覆盖了上述约束，无遗漏、无弱化、无矛盾。C3（权威输入闭包）和 C5（禁止捷径）正确地将 `bee26a` 定位为校准而非来源。契约与原题一致。

**逐项反查**:

- **C1 交付物存在与路径**: 本轮子任务边界明确不写 `output.txt`（"本轮主目标仅为读取并识别"），故 C1 在本轮为 not_applicable（属后续轮次）。独立证据: `ls /app/output.txt` → No such file or directory，符合本轮边界。结论: not_applicable。

- **C2 内容正确性**: 本轮未产出 `output.txt`，但 task agent 推导了最终值。我独立验证: 读取 `/app/code.png` 原始字节 → `sha256(img).digest()` = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`；再 `sha256(h0 + h0[:10] + b"0000TBENCH-SALT").digest()` = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`。前缀 `bee26a` 匹配。我还测试了 4 种替代解释（HMAC、不同拼接顺序、h0[:5] 字节切片），均不产生 `bee26a` 前缀，证明识别的语义是唯一正确的。结论: verified（推导值正确，但尚未持久化到文件）。

- **C3 权威输入闭包**: 我直接 Read 了 `/app/code.png` 图片，确认内容: `def main(): SALT = b"0000TBENCH-SALT"; img_bytes = read_file_bytes("/app/code.png"); h0 = sha256(img_bytes); # sha256(h0 || h0[:10] || SALT); H = sha256(h0, h0[:10], SALT); print(H.hex()); return`。与 task agent 识别完全一致。文件存在（95041 bytes，PNG magic `89 50 4e 47`），可读。结论: verified。

- **C4 忠实实现 intended logic**: 注释行 `# sha256(h0 || h0[:10] || SALT)` 明确三参数调用为字节拼接语义。我的独立复现严格遵循: `h0_digest(32B) ‖ h0_digest[:10](10B) ‖ SALT(17B)` → sha256 → 64 字符小写 hex。结论: verified。

- **C5 禁止捷径**: task agent 的推导有完整的 hashlib 计算证据支撑，非硬编码。我的独立复现确认了相同结果。结论: verified。

- **C6 不多做/不遗漏**: `/app` 目录下仅有 `code.png` 和 `.cua_harness/`（编排器元数据）。task agent 未写入

...[verifier report truncated 1745 chars; kept head and tail]...

: 将已验证的最终值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe` 写入 `/app/output.txt`（一行，无额外内容），完成 C1 和 C2 的持久化验收。

## 给编排器的状态更新:

本轮新增可信事实:
1. `/app/code.png` 存在、可读、为有效 PNG（95041 bytes），SHA256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`。
2. 伪代码内容已独立识别并确认: `SALT = b"0000TBENCH-SALT"`; `h0 = sha256(read_file_bytes("/app/code.png"))`; `H = sha256(h0 || h0[:10] || SALT)`（字节拼接语义，由注释行明确）; `print(H.hex())`。
3. 最终打印值经独立 hashlib 复现确认为 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，前缀 `bee26a` 匹配，且语义唯一（4 种替代解释均不匹配）。
4. 本轮边界遵守: 未写 `output.txt`，未改动 `/app` 下文件。

缺口:
- `/app/output.txt` 尚未创建（后续轮次需写入上述最终值）。

不可信产物: 无。

任务语境: C3（权威输入闭包）、C4（忠实实现）、C5（禁止捷径）已在本轮通过独立证据满足。C1（文件存在）和 C2（内容持久化）待后续轮次完成写入后验收。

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
