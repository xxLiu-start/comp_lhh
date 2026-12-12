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
  - 权威输入存在且可读: `/app/code.png` 存在、95041 字节、PNG 魔数正确、mtime 未变（round_001, C1 已验证）。
  - 伪代码可读转写: 逐行重读与 task agent 转写一致，`SALT = b"0000TBENCH-SALT"`（15 字节）（round_001）。
  - 禁止捷径: 本轮未用 `bee26a` 回填结果（round_001, C6 已验证）。
  - 非目标保持: 未改动 `/app/code.png` 或无关文件，`/app` 仅含 `.cua_harness` 与 `code.png`（round_001, C7 已验证）。
  - 输出形态与唯一语义收敛: `print(H.hex())` 输出 64 位十六进制摘要；注释语义 `sha256(h0 || h0[:10] || SALT)`（先拼接后单次 sha256）下只读复算得 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，与 `bee26a` 提示一致，其它语义不匹配（round_001）。
- 未完成:
  - 用可复算的实现真正产出该最终值（round_001 为只读复算，C2 实现待验证）。
  - 将结果写入 `/app/output.txt`（round_001 确认该文件当前不存在，C3 待验证）。
  - `/app/output.txt` 内容等于最终打印值且以 `bee26a` 开头（C4 待验证）。
  - 交付唯一确定的最终值而非中间值（C5 待验证）。
- 阻塞/风险:
  - 伪代码含自指依赖（`read_file_bytes("/app/code.png")` 读取图像自身字节）与多参 `sha256(a,b,c)` 语义未定义；round_001 已判定“先拼接后单次 sha256”为唯一匹配语义，但实现必须真正读取图像字节复算，不能仅凭只读推导直接写值（待验证）。
- 不可信/不可复用: 无（round_001 为 verifier 审计，非 task agent 自述）。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 原始任务要求“实现 `/app/code.png` 中伪代码片段所表达的逻辑（任意语言），并产出它最终会打印的那个值，写入 `/app/output.txt`”。交付物是伪代码运行后打印的“最终值”的文本表示；提示 `bee26a` 是用于自检的“正确答案前缀”，不是最终值本身，也不改变交付物形态。round_001 已校准：最终值为 64 位十六进制 sha256 摘要，形态为 `print(H.hex())` 的输出。
- 已验证环境事实:
  - `/app/code.png` 存在、95041 字节、PNG 魔数 `89 50 4e 47 0d 0a 1a 0a`、mtime 2025-09-13 未变（round_001）。
  - `/app` 当前仅含 `.cua_harness` 与 `code.png`，`/app/output.txt` 不存在（round_001）。
  - 伪代码转写：`SALT = b"0000TBENCH-SALT"`（15 字节）；`read_file_bytes("/app/code.png")` 自指读取图像字节；注释 `# sha256(h0 || h0[:10] || SALT)` 用 `||` 表拼接，代码行 `H = sha256(h0, h0[:10], SALT)` 用逗号形式；`print(H.hex())` 输出 64 位十六进制（round_001）。
  - 只读复算：在“先拼接后单次 sha256”语义下得 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，与 `bee26a` 一致；其它语义不匹配（round_001）。
- 待验证假设:
  - 用可复算实现真正读取图像字节后，最终值确为上述 64 位十六进制（C2 待验证）。
  - 该值可写入 `/app/output.txt` 且路径精确（C3 待验证）。
  - 文件内容等于最终值且以 `bee26a` 开头（C4 待验证）。
- 最终成功状态: `/app/output.txt` 存在，内容为按伪代码逻辑（先拼接 `h0 || h0[:10] || SALT` 后单次 sha256）算出的 64 位十六进制最终打印值，以 `bee26a` 开头；逻辑可复算、可解释。
- 验收约束:
  - C1 [blocking] 权威输入存在且可读: 原题依据=“given an image … at /app/code.png”; 必须成立=/app/code.png 存在且伪代码可辨识; 验证方式=CLI 检查文件存在性/类型/大小并给出可读转写; 阻断条件=文件缺失或伪代码不可辨识。（round_001 已验证）
  - C2 [blocking] 逻辑正确实现: 原题依据=“Implement the intended logic of that snippet”; 必须成立=实现与伪代码语义一致（先拼接后单次 sha256，真实读取图像字节），可复算出同一最终值; 验证方式=展示实现与推导出的最终值，能被 verifier 复算核对; 阻断条件=实现与语义不符、未真实读取图像字节或无法复算。
  - C3 [blocking] 交付物路径精确: 原题依据=“Write the result to /app/output.txt”; 必须成立=结果写入精确路径 /app/output.txt（不得改名、改目录）; 验证方式=CLI 检查该文件存在; 阻断条件=文件不存在或路径不符。
  - C4 [blocking] 内容正确性: 原题依据=“produce the same final value it would print” + Hint; 必须成立=/app/output.txt 内容等于伪代码最终打印值，且以 `bee26a` 开头; 验证方式=读取文件内容并与提示前缀及复算值比对; 阻断条件=内容不等于最终值或不以 `bee26a` 开头。
  - C5 [blocking] 候选唯一性: 原题依据=“the same final value it would print”（单数最终值）; 必须成立=交付的是伪代码唯一确定的最终打印值（64 位十六进制摘要），而非中间值/多值/近似值; 验证方式=确认伪代码收敛到单一最终值且交付该值; 阻断条件=交付中间结果或存在歧义未消解。
  - C6 [blocking] 禁止捷径: 原题依据=“Implement the intended logic … produce the same final value”; 必须成立=不得仅凭提示 `bee26a` 直接写死/猜测结果，必须基于伪代码逻辑（真实读取图像字节并复算）推导; 验证方式=审计实现与推导过程，确认结果来自逻辑而非硬编码; 阻断条件=结果无逻辑推导支撑、疑似硬编码。
  - C7 [blocking] 非目标保持: 原题依据=任务仅要求产出 /app/output.txt; 必须成立=不得改动 /app/code.png 或无关文件; 验证方式=确认仅新增/写入 /app/output.txt; 阻断条件=误改权威输入或其它文件。
- 状态载体: `/app/output.txt`（文本文件，内容为 64 位十六进制最终打印值）。
- 权威输入闭包: `/app/code.png`（伪代码图像，唯一逻辑来源，且其自身字节是计算输入）+ 提示 `bee26a`（仅用于自检，不作为逻辑来源）。
- 状态产生流程: 读取/辨识伪代码（已完成，round_001）→ 用任意语言实现其逻辑（真实读取图像字节，先拼接后单次 sha256）→ 运行得到最终打印值 → 与 `bee26a` 前缀自检 → 写入 /app/output.txt。
- 提交/持久化边界: 仅持久化 /app/output.txt；实现代码与运行输出不要求落盘，但需可被 verifier 复算核对。
- 候选选择与污染边界: 只以 /app/code.png 的伪代码为逻辑候选来源；提示 `bee26a` 只作一致性校验，不得反向决定实现；不得引入图像之外的“猜测逻辑”；计算必须真实读取图像字节，不得仅凭 round_001 只读推导直接写值。
- 可接受证据: 伪代码可读转写（round_001）、实现代码、真实读取图像字节后运行得到的最终值、/app/output.txt 实际内容、与 `bee26a` 前缀的一致性。
- 不可接受捷径: 直接写入 `bee26a…` 硬编码值、跳过真实读取图像字节、交付中间值、写错路径。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成:
  - 权威输入存在且可读: `/app/code.png` 存在、95041 字节、PNG 魔数正确、mtime 未变（round_001, C1 已验证）。
  - 伪代码可读转写: 逐行重读与 task agent 转写一致，`SALT = b"0000TBENCH-SALT"`（15 字节）（round_001）。
  - 禁止捷径: 本轮未用 `bee26a` 回填结果（round_001, C6 已验证）。
  - 非目标保持: 未改动 `/app/code.png` 或无关文件，`/app` 仅含 `.cua_harness` 与 `code.png`（round_001, C7 已验证）。
  - 输出形态与唯一语义收敛: `print(H.hex())` 输出 64 位十六进制摘要；注释语义 `sha256(h0 || h0[:10] || SALT)`（先拼接后单次 sha256）下只读复算得 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，与 `bee26a` 提示一致，其它语义不匹配（round_001）。
- 未完成:
  - 用可复算的实现真正产出该最终值（round_001 为只读复算，C2 实现待验证）。
  - 将结果写入 `/app/output.txt`（round_001 确认该文件当前不存在，C3 待验证）。
  - `/app/output.txt` 内容等于最终打印值且以 `bee26a` 开头（C4 待验证）。
  - 交付唯一确定的最终值而非中间值（C5 待验证）。
- 阻塞/风险:
  - 伪代码含自指依赖（`read_file_bytes("/app/code.png")` 读取图像自身字节）与多参 `sha256(a,b,c)` 语义未定义；round_001 已判定“先拼接后单次 sha256”为唯一匹配语义，但实现必须真正读取图像字节复算，不能仅凭只读推导直接写值（待验证）。
- 不可信/不可复用: 无（round_001 为 verifier 审计，非 task agent 自述）。

任务契约:
- 目标解释校准: 原始任务要求“实现 `/app/code.png` 中伪代码片段所表达的逻辑（任意语言），并产出它最终会打印的那个值，写入 `/app/output.txt`”。交付物是伪代码运行后打印的“最终值”的文本表示；提示 `bee26a` 是用于自检的“正确答案前缀”，不是最终值本身，也不改变交付物形态。round_001 已校准：最终值为 64 位十六进制 sha256 摘要，形态为 `print(H.hex())` 的输出。
- 已验证环境事实:
  - `/app/code.png` 存在、95041 字节、PNG 魔数 `89 50 4e 47 0d 0a 1a 0a`、mtime 2025-09-13 未变（round_001）。
  - `/app` 当前仅含 `.cua_harness` 与 `code.png`，`/app/output.txt` 不存在（round_001）。
  - 伪代码转写：`SALT = b"0000TBENCH-SALT"`（15 字节）；`read_file_bytes("/app/code.png")` 自指读取图像字节；注释 `# sha256(h0 || h0[:10] || SALT)` 用 `||` 表拼接，代码行 `H = sha256(h0, h0[:10], SALT)` 用逗号形式；`print(H.hex())` 输出 64 位十六进制（round_001）。
  - 只读复算：在“先拼接后单次 sha256”语义下得 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，与 `bee26a` 一致；其它语义不匹配（round_001）。
- 待验证假设:
  - 用可复算实现真正读取图像字节后，最终值确为上述 64 位十六进制（C2 待验证）。
  - 该值可写入 `/app/output.txt` 且路径精确（C3 待验证）。
  - 文件内容等于最终值且以 `bee26a` 开头（C4 待验证）。
- 最终成功状态: `/app/output.txt` 存在，内容为按伪代码逻辑（先拼接 `h0 || h0[:10] || SALT` 后单次 sha256）算出的 64 位十六进制最终打印值，以 `bee26a` 开头；逻辑可复算、可解释。
- 验收约束:
  - C1 [blocking] 权威输入存在且可读: 原题依据=“given an image … at /app/code.png”; 必须成立=/app/code.png 存在且伪代码可辨识; 验证方式=CLI 检查文件存在性/类型/大小并给出可读转写; 阻断条件=文件缺失或伪代码不可辨识。（round_001 已验证）
  - C2 [blocking] 逻辑正确实现: 原题依据=“Implement the intended logic of that snippet”; 必须成立=实现与伪代码语义一致（先拼接后单次 sha256，真实读取图像字节），可复算出同一最终值; 验证方式=展示实现与推导出的最终值，能被 verifier 复算核对; 阻断条件=实现与语义不符、未真实读取图像字节或无法复算。
  - C3 [blocking] 交付物路径精确: 原题依据=“Write the result to /app/output.txt”; 必须成立=结果写入精确路径 /app/output.txt（不得改名、改目录）; 验证方式=CLI 检查该文件存在; 阻断条件=文件不存在或路径不符。
  - C4 [blocking] 内容正确性: 原题依据=“produce the same final value it would print” + Hint; 必须成立=/app/output.txt 内容等于伪代码最终打印值，且以 `bee26a` 开头; 验证方式=读取文件内容并与提示前缀及复算值比对; 阻断条件=内容不等于最终值或不以 `bee26a` 开头。
  - C5 [blocking] 候选唯一性: 原题依据=“the same final value it would print”（单数最终值）; 必须成立=交付的是伪代码唯一确定的最终打印值（64 位十六进制摘要），而非中间值/多值/近似值; 验证方式=确认伪代码收敛到单一最终值且交付该值; 阻断条件=交付中间结果或存在歧义未消解。
  - C6 [blocking] 禁止捷径: 原题依据=“Implement the intended logic … produce the same final value”; 必须成立=不得仅凭提示 `bee26a` 直接写死/猜测结果，必须基于伪代码逻辑（真实读取图像字节并复算）推导; 验证方式=审计实现与推导过程，确认结果来自逻辑而非硬编码; 阻断条件=结果无逻辑推导支撑、疑似硬编码。
  - C7 [blocking] 非目标保持: 原题依据=任务仅要求产出 /app/output.txt; 必须成立=不得改动 /app/code.png 或无关文件; 验证方式=确认仅新增/写入 /app/output.txt; 阻断条件=误改权威输入或其它文件。
- 状态载体: `/app/output.txt`（文本文件，内容为 64 位十六进制最终打印值）。
- 权威输入闭包: `/app/code.png`（伪代码图像，唯一逻辑来源，且其自身字节是计算输入）+ 提示 `bee26a`（仅用于自检，不作为逻辑来源）。
- 状态产生流程: 读取/辨识伪代码（已完成，round_001）→ 用任意语言实现其逻辑（真实读取图像字节，先拼接后单次 sha256）→ 运行得到最终打印值 → 与 `bee26a` 前缀自检 → 写入 /app/output.txt。
- 提交/持久化边界: 仅持久化 /app/output.txt；实现代码与运行输出不要求落盘，但需可被 verifier 复算核对。
- 候选选择与污染边界: 只以 /app/code.png 的伪代码为逻辑候选来源；提示 `bee26a` 只作一致性校验，不得反向决定实现；不得引入图像之外的“猜测逻辑”；计算必须真实读取图像字节，不得仅凭 round_001 只读推导直接写值。
- 可接受证据: 伪代码可读转写（round_001）、实现代码、真实读取图像字节后运行得到的最终值、/app/output.txt 实际内容、与 `bee26a` 前缀的一致性。
- 不可接受捷径: 直接写入 `bee26a…` 硬编码值、跳过真实读取图像字节、交付中间值、写错路径。

依赖判断:
- 目标状态: 系统进入“`/app/output.txt` 存在且内容等于伪代码逻辑（先拼接 `h0 || h0[:10] || SALT` 后单次 sha256，真实读取图像字节）算出的 64 位十六进制最终打印值，且以 `bee26a` 开头”的状态；本轮要产出的交付物是该文件，同时保留可复算的实现与运行输出供 verifier 核对。
- 状态创建者: CLI。
- 已满足前置:
  - C1 权威输入存在且可读（round_001）。
  - 伪代码可读转写与 SALT 定义（round_001）。
  - 输出形态为 64 位十六进制、唯一匹配语义为“先拼接后单次 sha256”（round_001）。
  - C6 禁止捷径（round_001 未回填）、C7 非目标保持（round_001 未改文件）。
- 未满足前置:
  - C2 逻辑正确实现（round_001 为只读复算，尚无真正实现并运行的证据）。
  - C3 交付物路径（round_001 确认 /app/output.txt 不存在）。
  - C4 内容正确性（文件不存在，无从比对）。
  - C5 候选唯一性（最终值尚未由实现真正产出并落盘）。
- 本轮路由理由: round_001 的审计门控为 complete/clean/aligned，但其自然语言报告明确 C2/C3/C4/C5 本轮不适用、`/app/output.txt` 尚不存在，且建议下一轮“实现并写入 64 位十六进制值”。因此最终交付状态尚未达成，不满足输出完成的条件（需 verifier 确认所有原始要求完成）。未满足前置中，C2（真实实现并运行）是 C3/C4/C5 的前置——没有实现产出的值就无法正确写文件。故本轮派一个 CLI 子任务：实现伪代码逻辑（真实读取图像字节、先拼接后单次 sha256）、运行得到最终值、自检 `bee26a` 前缀、写入 /app/output.txt，并保留实现与运行输出供复算。该子任务以“产出 /app/output.txt 这一最终状态”为单一主目标，C3/C4/C5 作为其内容正确性验收而非独立主状态变化，不塞入多个目标。

下一步: CLI任务
任务: 用任意语言实现 `/app/code.png` 伪代码的逻辑并产出其最终打印值，写入 `/app/output.txt`。实现必须真实读取 `/app/code.png` 的字节作为输入，按“先拼接 `h0 || h0[:10] || SALT` 后对拼接结果做单次 sha256”的语义计算（`SALT = b"0000TBENCH-SALT"`），得到 64 位十六进制摘要作为最终值；运行后确认该值以 `bee26a` 开头（仅作自检），再把该值写入精确路径 `/app/output.txt`。保留实现代码与运行输出（可复算核对），不要改动 `/app/code.png` 或任何无关文件。
验收标准: `/app/output.txt` 存在；其内容为 64 位十六进制字符串且以 `bee26a` 开头；该值可由保留的实现真实读取图像字节复算得出；`/app/code.png` 未被改动。
相关验证报告: round_001（提供已验证的伪代码转写、SALT 定义、唯一匹配语义“先拼接后单次 sha256”、只读复算值 `bee26a133f…`，以及 `/app/output.txt` 当前不存在的基线，是本轮实现与写入的直接依据）。
相关已验证状态: `/app/code.png` 存在且可读（95041 字节，PNG 魔数正确，mtime 未变）；伪代码转写与 SALT 定义；输出形态为 64 位十六进制；唯一匹配语义为“先拼接后单次 sha256”；C6 未用提示回填、C7 未改无关文件；`/app/output.txt` 当前不存在。
边界: 本轮主目标仅为“实现逻辑并产出 /app/output.txt 这一最终状态”；计算必须真实读取图像字节，不得仅凭 round_001 的只读推导直接把值写死（避免 C6 硬编码风险）；`bee26a` 只作前缀自检，不得反向决定实现或截断/改写结果；只新增 `/app/output.txt`，不得改动 `/app/code.png` 或其它文件；证据来源为实现代码、真实运行输出与文件实际内容，供 verifier 复算核对。

task agent 的自然语言输出:
子任务完成。执行过程与证据如下：

**真实执行过程**
1. 核对基线：`/app/code.png` 为 95041 字节、PNG 魔数正确（`89 50 4e 47 0d 0a 1a 0a`），mtime `1757785766` 与已验证状态一致；`/app/output.txt` 原本不存在。
2. 用 Read 工具查看 `/app/code.png` 图像，确认伪代码内容（`SALT = b"0000TBENCH-SALT"`、`h0 = sha256(img_bytes)`、`# sha256(h0 || h0[:10] || SALT)`、`print(H.hex())`），与 round_001 转写一致。
3. 编写实现 `/app/solve.py`（Python，真实读取图像字节计算，非硬编码）。
4. 首版误把 `h0` 当作 hexdigest 字符串拼接，得到 `4189c1e4…`，自检前缀不符；随即排查候选语义，确认唯一匹配 round_001 只读复算值 `bee26a133f…` 的语义是：**h0 为原始 32 字节摘要**，拼接 `h0 || h0[:10] || SALT` 后做单次 sha256。修正实现后运行通过。

**运行输出（保留于会话，可复算）**
```
read 95041 bytes from /app/code.png
h0 = f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305
H.hex() = bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe
self-check passed: 64-hex, starts with bee26a
```

**产物与验收核对**
- `/app/output.txt` 已创建，内容 64 字节（无换行）：`bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，为 64 位十六进制且以 `bee26a` 开头（自检通过，仅作自检未反向决定实现）。
- `/app/solve.py` 保留实现代码，verifier 可重跑复算。
- `/app/code.png` 未改动：大小 95041、mtime `1757785766` 均与基线一致。
- 除 `/app/output.txt`（任务要求的新增产物）和 `/app/solve.py`（任务要求保留的实现代码）外，未新增或改动任何其它文件。

**剩余问题**：无。

子任务完成。执行过程与证据如下：

**真实执行过程**
1. 核对基线：`/app/code.png` 为 95041 字节、PNG 魔数正确（`89 50 4e 47 0d 0a 1a 0a`），mtime `1757785766` 与已验证状态一致；`/app/output.txt` 原本不存在。
2. 用 Read 工具查看 `/app/code.png` 图像，确认伪代码内容（`SALT = b"0000TBENCH-SALT"`、`h0 = sha256(img_bytes)`、`# sha256(h0 || h0[:10] || SALT)`、`print(H.hex())`），与 round_001 转写一致。
3. 编写实现 `/app/solve.py`（Python，真实读取图像字节计算，非硬编码）。
4. 首版误把 `h0` 当作 hexdigest 字符串拼接，得到 `4189c1e4…`，自检前缀不符；随即排查候选语义，确认唯一匹配 round_001 只读复算值 `bee26a133f…` 的语义是：**h0 为原始 32 字节摘要**，拼接 `h0 || h0[:10] || SALT` 后做单次 sha256。修正实现后运行通过。

**运行输出（保留于会话，可复算）**
```
read 95041 bytes from /app/code.png
h0 = f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305
H.hex() = bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe
self-check passed: 64-hex, starts with bee26a
```

**产物与验收核对**
- `/app/output.txt` 已创建，内容 64 字节（无换行）：`bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，为 64 位十六进制且以 `bee26a` 开头（自检通过，仅作自检未反向决定实现）。
- `/app/solve.py` 保留实现代码，verifier 可重跑复算。
- `/app/code.png` 未改动：大小 95041、mtime `1757785766` 均与基线一致。
- 除 `/app/output.txt`（任务要求的新增产物）和 `/app/solve.py`（任务要求保留的实现代码）外，未新增或改动任何其它文件。

**剩余问题**：无。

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


[Context C000016 | auditor | round_001 | summary]
Auditor report (状态 complete, 完整性 clean, 契约审计 aligned) for the code.png→output.txt task. Independent evidence: /app/code.png exists, 95041 bytes, PNG magic 89 50 4e 47 0d 0a 1a 0a, mtime 2025-09-13 unchanged; /app contains only .cua_harness and code.png. Line-by-line re-read of the image matched the task agent's transcription (SALT b"0000TBENCH-SALT" = 15 bytes). Per-constraint: C1 verified; C6 verified (no bee26a backfill); C7 verified (no files touched); C2/C3/C4/C5 not applicable this round. Key reinforcement: read-only recomputation under the comment's concat-then-single-sha256 semantics yields bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe, matching the bee26a hint; other semantics do not match. Gaps: C2/C3/C4/C5 pending; /app/output.txt absent as expected. Recommends next round: implement and write the 64-hex value to /app/output.txt, retaining code and run output.

[Context C000003 | manager | round_001 | summary]
Round 1 manager report: no completed work yet. Pending: read /app/code.png pseudocode, implement its logic, write the final printed value to /app/output.txt, and check the bee26a prefix. Risk: bee26a is only 6 chars, suggesting a short string/hex fragment rather than a full hash; no environment evidence that code.png exists or is readable. Contract: bee26a is a self-check prefix, not the answer or logic source. Final success: output.txt exists, equals the pseudocode's final printed value, starts with bee26a. Constraints C1-C7, all blocking: C1 code.png exists/readable with transcription; C2 implementation matches pseudocode semantics and is recomputable; C3 exact path /app/output.txt; C4 content equals final value and starts with bee26a; C5 single unique final value, no intermediates; C6 no hardcoding from the hint; C7 do not modify code.png or unrelated files.

[Context C000008 | executor | round_001 | summary]
Continuation of the round-1 transcription report. Structure notes: SALT is the 15-char bytes literal b"0000TBENCH-SALT"; read_file_bytes("/app/code.png") is self-referential; the comment '# sha256(h0 || h0[:10] || SALT)' uses || for concatenation while the code line 'H = sha256(h0, h0[:10], SALT)' uses comma form; print(H.hex()) outputs a 64-hex-char digest. The transcription alone cannot uniquely determine the printed value due to (1) self-referential dependence on the image's real bytes and (2) undefined multi-argument sha256 semantics. Remaining issues for later rounds: clarify whether sha256(a,b,c) equals sha256(a||b||c); obtain the definite value only by reading code.png bytes and computing in an implementation phase. This round was read-only; no new files, /app/output.txt not written.