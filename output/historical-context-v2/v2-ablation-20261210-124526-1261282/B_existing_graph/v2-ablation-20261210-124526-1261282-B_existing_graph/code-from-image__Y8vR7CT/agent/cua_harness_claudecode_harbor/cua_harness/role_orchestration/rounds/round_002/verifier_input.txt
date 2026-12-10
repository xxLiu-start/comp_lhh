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
  - `/app/code.png` 存在（95041 字节）、为合法 PNG（魔数校验通过）——`round_001`。
  - 图片伪代码已被忠实转写并经 verifier 独立读取逐行确认；意图逻辑为 `sha256(sha256(file_bytes) || sha256(file_bytes)[:10] || b"0000TBENCH-SALT").hex()`，打印 `H.hex()`——`round_001`。
  - 权威输入闭包成立：`/app` 目录干净，仅 `code.png` 与 harness 目录，无图片外输入——`round_001`。
  - 可信中间产物：`/app/code.png` 文件字节 SHA-256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（供实现时核对 h0）——`round_001`。
- 未完成:
  - 实际实现并运行该逻辑，得到最终打印值——待验证（`round_001` 中 C2/C6 的运行部分标记为后续轮次）。
  - 校验输出前缀为 `bee26a`——待验证（C2，`round_001` 列为缺口）。
  - 将最终值以纯文本单值写入 `/app/output.txt`——待验证（C3/C4，`round_001` 确认 output.txt 当前不存在）。
- 阻塞/风险: 无（`round_001` 无阻断约束）；风险仅为“硬编码或臆造值”——必须对真实文件字节计算，不得凭 `bee26a` 前缀反推完整答案。
- 不可信/不可复用: 无（`round_001` 确认 `/app` 下无 task agent 遗留实现产物）。
- 待验证: 最终值是否等于真实计算结果且以 `bee26a` 开头；`/app/output.txt` 是否被正确落盘且为纯文本单值。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 继承 `round_001` 已校准解释——读取 `/app/code.png` 伪代码，实现其意图逻辑（`h0=sha256(文件字节)`；`H=sha256(h0 || h0[:10] || b"0000TBENCH-SALT")`；打印 `H.hex()`），把最终打印值写入 `/app/output.txt`。提示 `bee26a` 仅作正确性校验信号，非答案、非捷径。
- 已验证环境事实:
  - `/app/code.png` 存在、95041 字节、合法 PNG（`round_001`）。
  - 伪代码忠实转写并经 verifier 独立确认，意图逻辑如上（`round_001`）。
  - `/app/code.png` 文件字节 SHA-256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（`round_001`）。
  - `/app` 目录干净，无图片外输入、无遗留产物（`round_001`）。
  - `/app/output.txt` 当前不存在（`round_001`）。
- 待验证假设: 存在可运行的语言/解释器（如 python3）来执行实现；对真实文件字节计算出的 `H.hex()` 以 `bee26a` 开头；`/app/output.txt` 可被创建/覆盖写入且能落盘为纯文本单值。
- 最终成功状态: `/app/output.txt` 存在，其内容等于对 `/app/code.png` 真实字节执行意图逻辑后打印的最终值（`sha256(sha256(file_bytes) || sha256(file_bytes)[:10] || b"0000TBENCH-SALT").hex()`），该值以 `bee26a` 开头，且为纯文本单值（无解释/日志/多行噪声）。
- 验收约束:
  - C1 [blocking] 权威输入: 原题依据="You're given an image of a pseudocode snippet at `/app/code.png`"; 必须成立=实现所依据的伪代码来自对图片的忠实读取/转写; 验证方式=verifier 独立读取图片比对转写; 阻断条件=使用与图片不符的逻辑。状态=已 verified（`round_001`）。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print" 及 "correct answer starts with `bee26a`"; 必须成立=`/app/output.txt` 内容等于对真实文件字节执行意图逻辑后的最终打印值，且以 `bee26a` 开头; 验证方式=CLI 独立复算 `sha256(sha256(png_bytes) || sha256(png_bytes)[:10] || b"0000TBENCH-SALT").hex()` 并核对前缀与完整值; 阻断条件=值不以 `bee26a` 开头，或逻辑与意图不符，或基于硬编码/臆造。状态=待验证（本轮闭合）。
  - C3 [blocking] 最终交付物与路径: 原题依据="Write the result to `/app/output.txt`"; 必须成立=结果写入精确路径 `/app/output.txt`; 验证方式=CLI 检查该文件存在且内容非空; 阻断条件=写到其它路径、文件名不符或未落盘。状态=待验证（本轮闭合）。
  - C4 [blocking] 状态载体: 原题依据=交付物为"the result"; 必须成立=最终值以纯文本形式保存在 `/app/output.txt`（值本身，不含多余解释/日志/多行噪声）; 验证方式=CLI 读取文件内容确认即最终值; 阻断条件=文件混入非结果内容或格式不符。状态=待验证（本轮闭合）。
  - C5 [blocking] 权威输入闭包: 原题依据=输入仅为图片; 必须成立=除 `/app/code.png` 与提示外不引入额外假设性输入; 验证方式=CLI 确认实现只依赖图片转写出的伪代码; 阻断条件=凭空引入图片中不存在的参数/数据。状态=已 verified（`round_001`）。
  - C6 [blocking] 禁止捷径: 原题依据="Implement the intended logic ... in any language"; 必须成立=必须对真实文件字节实际实现并运行逻辑得到值，不能仅凭 `bee26a` 前缀臆造/硬编码完整答案; 验证方式=CLI 展示实现代码与运行过程/输出，且 h0 与 `round_001` 给出的文件 SHA-256 一致; 阻断条件=无可运行实现、直接手写猜测值、或硬编码结果。状态=待验证（本轮闭合）。
- 状态载体: `/app/output.txt`（最终值）；中间载体为实现代码（语言不限）。
- 权威输入闭包: `/app/code.png`（伪代码来源，其字节 SHA-256 已知）+ 提示（前缀 `bee26a`，仅校验）。
- 状态产生流程: 读取 `/app/code.png` 真实字节 → 用任意语言实现 `h0=sha256(bytes)`、`H=sha256(h0 || h0[:10] || SALT)` → 运行得到 `H.hex()` → 校验前缀 `bee26a` → 以纯文本单值写入 `/app/output.txt`。
- 提交/持久化边界: 本轮推进到“实现并运行逻辑、校验前缀、把最终值落盘到 `/app/output.txt`”；这是对 `/app/output.txt` 的唯一一次创建/写入，内容必须为纯文本单值。
- 候选选择与污染边界: 候选子任务为“实现并运行意图逻辑并把最终值写入 `/app/output.txt`”；避免在此轮引入额外输入文件或改动 `/app/code.png`；计算必须基于真实文件字节，不得硬编码。
- 可接受证据: CLI 展示的实现代码、运行过程与输出值、对 `/app/output.txt` 的读取（确认纯文本单值且以 `bee26a` 开头）、h0 与 `round_001` 文件 SHA-256 的一致性核对。
- 不可接受捷径: 凭 `bee26a` 前缀反推/硬编码完整答案；跳过对真实文件字节的计算；在 `/app/output.txt` 写入解释、日志或多行噪声；改动 `/app/code.png`。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成:
  - `/app/code.png` 存在（95041 字节）、为合法 PNG（魔数校验通过）——`round_001`。
  - 图片伪代码已被忠实转写并经 verifier 独立读取逐行确认；意图逻辑为 `sha256(sha256(file_bytes) || sha256(file_bytes)[:10] || b"0000TBENCH-SALT").hex()`，打印 `H.hex()`——`round_001`。
  - 权威输入闭包成立：`/app` 目录干净，仅 `code.png` 与 harness 目录，无图片外输入——`round_001`。
  - 可信中间产物：`/app/code.png` 文件字节 SHA-256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（供实现时核对 h0）——`round_001`。
- 未完成:
  - 实际实现并运行该逻辑，得到最终打印值——待验证（`round_001` 中 C2/C6 的运行部分标记为后续轮次）。
  - 校验输出前缀为 `bee26a`——待验证（C2，`round_001` 列为缺口）。
  - 将最终值以纯文本单值写入 `/app/output.txt`——待验证（C3/C4，`round_001` 确认 output.txt 当前不存在）。
- 阻塞/风险: 无（`round_001` 无阻断约束）；风险仅为“硬编码或臆造值”——必须对真实文件字节计算，不得凭 `bee26a` 前缀反推完整答案。
- 不可信/不可复用: 无（`round_001` 确认 `/app` 下无 task agent 遗留实现产物）。
- 待验证: 最终值是否等于真实计算结果且以 `bee26a` 开头；`/app/output.txt` 是否被正确落盘且为纯文本单值。

任务契约:
- 目标解释校准: 继承 `round_001` 已校准解释——读取 `/app/code.png` 伪代码，实现其意图逻辑（`h0=sha256(文件字节)`；`H=sha256(h0 || h0[:10] || b"0000TBENCH-SALT")`；打印 `H.hex()`），把最终打印值写入 `/app/output.txt`。提示 `bee26a` 仅作正确性校验信号，非答案、非捷径。
- 已验证环境事实:
  - `/app/code.png` 存在、95041 字节、合法 PNG（`round_001`）。
  - 伪代码忠实转写并经 verifier 独立确认，意图逻辑如上（`round_001`）。
  - `/app/code.png` 文件字节 SHA-256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（`round_001`）。
  - `/app` 目录干净，无图片外输入、无遗留产物（`round_001`）。
  - `/app/output.txt` 当前不存在（`round_001`）。
- 待验证假设: 存在可运行的语言/解释器（如 python3）来执行实现；对真实文件字节计算出的 `H.hex()` 以 `bee26a` 开头；`/app/output.txt` 可被创建/覆盖写入且能落盘为纯文本单值。
- 最终成功状态: `/app/output.txt` 存在，其内容等于对 `/app/code.png` 真实字节执行意图逻辑后打印的最终值（`sha256(sha256(file_bytes) || sha256(file_bytes)[:10] || b"0000TBENCH-SALT").hex()`），该值以 `bee26a` 开头，且为纯文本单值（无解释/日志/多行噪声）。
- 验收约束:
  - C1 [blocking] 权威输入: 原题依据="You're given an image of a pseudocode snippet at `/app/code.png`"; 必须成立=实现所依据的伪代码来自对图片的忠实读取/转写; 验证方式=verifier 独立读取图片比对转写; 阻断条件=使用与图片不符的逻辑。状态=已 verified（`round_001`）。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print" 及 "correct answer starts with `bee26a`"; 必须成立=`/app/output.txt` 内容等于对真实文件字节执行意图逻辑后的最终打印值，且以 `bee26a` 开头; 验证方式=CLI 独立复算 `sha256(sha256(png_bytes) || sha256(png_bytes)[:10] || b"0000TBENCH-SALT").hex()` 并核对前缀与完整值; 阻断条件=值不以 `bee26a` 开头，或逻辑与意图不符，或基于硬编码/臆造。状态=待验证（本轮闭合）。
  - C3 [blocking] 最终交付物与路径: 原题依据="Write the result to `/app/output.txt`"; 必须成立=结果写入精确路径 `/app/output.txt`; 验证方式=CLI 检查该文件存在且内容非空; 阻断条件=写到其它路径、文件名不符或未落盘。状态=待验证（本轮闭合）。
  - C4 [blocking] 状态载体: 原题依据=交付物为"the result"; 必须成立=最终值以纯文本形式保存在 `/app/output.txt`（值本身，不含多余解释/日志/多行噪声）; 验证方式=CLI 读取文件内容确认即最终值; 阻断条件=文件混入非结果内容或格式不符。状态=待验证（本轮闭合）。
  - C5 [blocking] 权威输入闭包: 原题依据=输入仅为图片; 必须成立=除 `/app/code.png` 与提示外不引入额外假设性输入; 验证方式=CLI 确认实现只依赖图片转写出的伪代码; 阻断条件=凭空引入图片中不存在的参数/数据。状态=已 verified（`round_001`）。
  - C6 [blocking] 禁止捷径: 原题依据="Implement the intended logic ... in any language"; 必须成立=必须对真实文件字节实际实现并运行逻辑得到值，不能仅凭 `bee26a` 前缀臆造/硬编码完整答案; 验证方式=CLI 展示实现代码与运行过程/输出，且 h0 与 `round_001` 给出的文件 SHA-256 一致; 阻断条件=无可运行实现、直接手写猜测值、或硬编码结果。状态=待验证（本轮闭合）。
- 状态载体: `/app/output.txt`（最终值）；中间载体为实现代码（语言不限）。
- 权威输入闭包: `/app/code.png`（伪代码来源，其字节 SHA-256 已知）+ 提示（前缀 `bee26a`，仅校验）。
- 状态产生流程: 读取 `/app/code.png` 真实字节 → 用任意语言实现 `h0=sha256(bytes)`、`H=sha256(h0 || h0[:10] || SALT)` → 运行得到 `H.hex()` → 校验前缀 `bee26a` → 以纯文本单值写入 `/app/output.txt`。
- 提交/持久化边界: 本轮推进到“实现并运行逻辑、校验前缀、把最终值落盘到 `/app/output.txt`”；这是对 `/app/output.txt` 的唯一一次创建/写入，内容必须为纯文本单值。
- 候选选择与污染边界: 候选子任务为“实现并运行意图逻辑并把最终值写入 `/app/output.txt`”；避免在此轮引入额外输入文件或改动 `/app/code.png`；计算必须基于真实文件字节，不得硬编码。
- 可接受证据: CLI 展示的实现代码、运行过程与输出值、对 `/app/output.txt` 的读取（确认纯文本单值且以 `bee26a` 开头）、h0 与 `round_001` 文件 SHA-256 的一致性核对。
- 不可接受捷径: 凭 `bee26a` 前缀反推/硬编码完整答案；跳过对真实文件字节的计算；在 `/app/output.txt` 写入解释、日志或多行噪声；改动 `/app/code.png`。

依赖判断:
- 目标状态: 系统进入“`/app/output.txt` 已存在，内容为对 `/app/code.png` 真实字节执行意图逻辑 `sha256(sha256(bytes) || sha256(bytes)[:10] || b"0000TBENCH-SALT").hex()` 得到的最终打印值，且该值以 `bee26a` 开头、为纯文本单值”的状态；要判断的问题是最终值是否正确落盘且前缀/格式满足 C2/C3/C4/C6。
- 状态创建者: CLI。
- 已满足前置:
  - 权威输入已确认：`/app/code.png` 存在、95041 字节、合法 PNG，伪代码已忠实转写并经 verifier 独立确认（`round_001`，C1 verified）。
  - 意图逻辑已明确：`sha256(sha256(file_bytes) || sha256(file_bytes)[:10] || b"0000TBENCH-SALT").hex()`（`round_001`）。
  - 文件字节 SHA-256 已知（`f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`），可作为 h0 核对基准（`round_001`）。
  - 输入闭包成立、`/app` 干净、`/app/output.txt` 当前不存在（`round_001`，C5 verified）。
- 未满足前置:
  - 逻辑尚未被实际实现并运行，最终值未产生（C6 运行部分待验证）。
  - 最终值未校验前缀 `bee26a`（C2 待验证）。
  - `/app/output.txt` 尚未落盘、未确认纯文本单值（C3/C4 待验证）。
- 本轮路由理由: 权威输入与意图逻辑这一最关键前置已被 `round_001` 确认，剩余未满足前置（实现运行、前缀校验、落盘）同属一个主状态变化——“产出并写入最终值”。按“每轮一个 CLI 主目标”原则，本轮派一个子任务闭合 C2/C3/C4/C6，即实现并运行逻辑、校验前缀、把最终值以纯文本单值写入 `/app/output.txt`。

下一步: CLI任务
任务: 基于 `round_001` 已确认的意图逻辑，用任意语言对 `/app/code.png` 的真实文件字节实现并运行 `h0=sha256(bytes)`、`H=sha256(h0 || h0[:10] || b"0000TBENCH-SALT")`，得到 `H.hex()` 作为最终打印值；确认该值以 `bee26a` 开头后，把这个最终值以纯文本单值写入 `/app/output.txt`。
验收标准: `/app/output.txt` 存在且内容即最终值本身（纯文本单值，无解释/日志/多行噪声）；该值以 `bee26a` 开头；h0 与 `round_001` 给出的文件 SHA-256 `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305` 一致（证明基于真实文件字节计算而非硬编码）。
相关验证报告: `round_001`——其独立确认的伪代码转写、意图逻辑、文件字节 SHA-256（h0 基准）与“`/app/output.txt` 当前不存在、`/app` 干净”的事实，是本轮实现与落盘的唯一权威输入依据。
相关已验证状态: `/app/code.png` 存在且为合法 PNG（95041 字节）；伪代码已忠实转写、意图逻辑为 `sha256(sha256(file_bytes) || sha256(file_bytes)[:10] || b"0000TBENCH-SALT").hex()`；文件字节 SHA-256 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`；`/app` 目录干净、`/app/output.txt` 当前不存在（均 `round_001`）。
边界: 本轮主目标仅为“实现并运行逻辑并把最终值以纯文本单值写入 `/app/output.txt`”；计算必须基于 `/app/code.png` 的真实文件字节，不得硬编码或凭 `bee26a` 前缀臆造/反推完整答案；不得改动 `/app/code.png`、不得引入图片外的额外输入；`/app/output.txt` 只写最终值本身，不混入解释、日志或多行噪声；证据来源为实现代码、运行输出与对 `/app/output.txt` 的读取。

task agent 的自然语言输出:
I'll start by verifying the current state — that `/app/code.png` exists and its SHA-256 matches the round_001 baseline.

Baseline confirmed: SHA-256 matches `f4d03304...`, file is 95041 bytes, and `output.txt` doesn't exist yet. Now I'll implement and run the logic based on the real file bytes.

Now I'll verify the output file contains exactly the final value with no noise.

`xxd` isn't available, but the byte count (64) and line count (0) already confirm it. Let me do a final byte-level check with `od`.

子任务已完成。以下是真实执行过程与证据。

## 执行过程

1. **校验基线**（复用 round_001 权威输入）
   - `sha256sum /app/code.png` → `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`，与 round_001 给出的文件字节 SHA-256 完全一致。
   - 文件大小 95041 字节；`/app/output.txt` 此前不存在（`No such file or directory`）。

2. **实现并运行逻辑**（Python，基于真实文件字节，非硬编码）
   - 读取 `/app/code.png` 原始字节。
   - `h0 = sha256(bytes)` → `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（与基线一致，证明计算源自真实文件字节）。
   - `H = sha256(h0 || h0[:10] || b"0000TBENCH-SALT")` → `H.hex()` = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`。
   - 断言 `final.startswith("bee26a")` → `True`。
   - 以纯文本单值写入 `/app/output.txt`（无换行、无日志）。

3. **验证产物**
   - `cat /app/output.txt` → 仅一行 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`。
   - `wc -c` → 64 字节（恰好一个 64 位 hex 值，无尾部换行）。
   - `wc -l` → 0（无换行符，单值）。
   - `od -c` 末尾字节为 `...c e 3 d e f e`，确认无 `\n` 或其他噪声。

## 验收标准核对

- ✅ `/app/output.txt` 存在，内容即最终值本身（纯文本单值，无解释/日志/多行噪声，64 字节无换行）。
- ✅ 该值以 `bee26a` 开头（`bee26a133f...`）。
- ✅ h0 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`，与 round_001 文件 SHA-256 一致（基于真实文件字节计算，非硬编码/臆造）。

## 边界遵守

- 未改动 `/app/code.png`；未引入图片外额外输入；`/app/output.txt` 只写最终值本身。
- 未生成与本子任务无关的其它产物。

## 产物路径

- 最终值文件：`/app/output.txt` → `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`

无剩余问题，本轮子任务已闭环。

子任务已完成。以下是真实执行过程与证据。

## 执行过程

1. **校验基线**（复用 round_001 权威输入）
   - `sha256sum /app/code.png` → `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`，与 round_001 给出的文件字节 SHA-256 完全一致。
   - 文件大小 95041 字节；`/app/output.txt` 此前不存在（`No such file or directory`）。

2. **实现并运行逻辑**（Python，基于真实文件字节，非硬编码）
   - 读取 `/app/code.png` 原始字节。
   - `h0 = sha256(bytes)` → `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`（与基线一致，证明计算源自真实文件字节）。
   - `H = sha256(h0 || h0[:10] || b"0000TBENCH-SALT")` → `H.hex()` = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`。
   - 断言 `final.startswith("bee26a")` → `True`。
   - 以纯文本单值写入 `/app/output.txt`（无换行、无日志）。

3. **验证产物**
   - `cat /app/output.txt` → 仅一行 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`。
   - `wc -c` → 64 字节（恰好一个 64 位 hex 值，无尾部换行）。
   - `wc -l` → 0（无换行符，单值）。
   - `od -c` 末尾字节为 `...c e 3 d e f e`，确认无 `\n` 或其他噪声。

## 验收标准核对

- ✅ `/app/output.txt` 存在，内容即最终值本身（纯文本单值，无解释/日志/多行噪声，64 字节无换行）。
- ✅ 该值以 `bee26a` 开头（`bee26a133f...`）。
- ✅ h0 = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`，与 round_001 文件 SHA-256 一致（基于真实文件字节计算，非硬编码/臆造）。

## 边界遵守

- 未改动 `/app/code.png`；未引入图片外额外输入；`/app/output.txt` 只写最终值本身。
- 未生成与本子任务无关的其它产物。

## 产物路径

- 最终值文件：`/app/output.txt` → `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`

无剩余问题，本轮子任务已闭环。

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
