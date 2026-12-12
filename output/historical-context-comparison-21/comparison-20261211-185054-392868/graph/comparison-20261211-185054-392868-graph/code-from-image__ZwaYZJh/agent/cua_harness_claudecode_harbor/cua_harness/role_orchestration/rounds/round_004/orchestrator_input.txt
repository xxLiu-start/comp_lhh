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
You're given an image of a pseudocode snippet at `/app/code.png`. Implement the intended logic of that snippet in any language and produce the same final value it would print. Write the result to `/app/output.txt`.
 - Hint:
   - For helping you make sure your solution is correct, the correct answer starts with `bee26a`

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
- 目标解释校准: 原始任务要求“实现 `/app/code.png` 中伪代码片段所表达的逻辑（任意语言），并产出它最终会打印的那个值，写入 `/app/output.txt`”。交付物是伪代码运行后打印的“最终值”的文本表示；提示 `bee26a` 是用于自检的“正确答案前缀”，不是最终值本身，也不改变交付物形态。round_001 已校准：最终值为 64 位十六进制 sha256 摘要，形态为 `print(H.hex())` 的输出。
- 已验证环境事实:
  - `/app/code.png` 存在、95041 字节、PNG 魔数 `89 50 4e 47 0d 0a 1a 0a`、mtime 2025-09-13 未变（round_001）。
  - 伪代码转写（verifier 独立重读核对）：`SALT = b"0000TBENCH-SALT"`（15 字节）；`img_bytes = read_file_bytes("/app/code.png")` 自指读取图像字节；`h0 = sha256(img_bytes)`；注释 `# sha256(h0 || h0[:10] || SALT)` 用 `||` 表拼接，代码行 `H = sha256(h0, h0[:10], SALT)` 用逗号形式；`print(H.hex())` 输出 64 位十六进制（round_001）。
  - 只读复算（verifier 独立、真实读取图像字节）：在“先拼接 `h0 || h0[:10] || SALT` 后单次 sha256”语义下得 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，与 `bee26a` 一致；链式/忽略切片等其它语义均不匹配（round_001）。
  - round_002 verifier 审计因 verifier 窗口改动 `/app/output.txt` 被 harness 判定完整性 violation、整轮作废；round_002 诊断报告中 C1–C7 verified 及 `/app/output.txt`、`/app/solve.py` 可信产物结论不可复用（round_002）。
- 待验证假设:
  - 用可复算实现真正读取图像字节后，最终值确为上述 64 位十六进制（C2 待验证）。
  - 该值可写入精确路径 `/app/output.txt`（C3 待验证）。
  - `/app/output.txt` 内容等于最终值且以 `bee26a` 开头（C4 待验证）。
  - `/app/output.txt` 与 `/app/solve.py` 当前实际存在性与内容（round_002 作废后待验证）。
- 最终成功状态: `/app/output.txt` 存在，内容为按伪代码逻辑（先拼接 `h0 || h0[:10] || SALT` 后单次 sha256，真实读取图像字节）算出的 64 位十六进制最终打印值，以 `bee26a` 开头；逻辑可复算、可解释。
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

上一轮当前任务状态:
当前任务状态:
- 已完成:
  - 权威输入存在且可读: `/app/code.png` 存在、95041 字节、PNG 魔数 `89 50 4e 47 0d 0a 1a 0a`、mtime 2025-09-13 未变（round_001, C1 已验证）。
  - 伪代码可读转写: verifier 逐行独立重读图像，与 task agent 转写一致，`SALT = b"0000TBENCH-SALT"`（15 字节）（round_001）。
  - 禁止捷径（round_001 范围）: 本轮未用 `bee26a` 回填结果（round_001, C6 已验证）。
  - 非目标保持（round_001 范围）: 未改动 `/app/code.png` 或无关文件（round_001, C7 已验证）。
  - 输出形态与唯一语义收敛: `print(H.hex())` 输出 64 位十六进制摘要；round_001 verifier 只读复算（真实读取图像字节、先拼接 `h0 || h0[:10] || SALT` 后单次 sha256）得 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，与 `bee26a` 一致，其它语义不匹配（round_001）。
- 未完成:
  - 用可复算实现真正产出最终值（C2 待验证）。
  - 将结果写入精确路径 `/app/output.txt`（C3 待验证）。
  - `/app/output.txt` 内容等于最终打印值且以 `bee26a` 开头（C4 待验证）。
  - 交付唯一确定的最终值而非中间值（C5 待验证）。
- 阻塞/风险:
  - round_002 verifier 审计门控为 `状态: blocked / 完整性: violation / 契约审计: unknown`：verifier 窗口在检查期间改动了 `/app/output.txt`（观测到变更路径 `/app/output.txt`，harness 未确认已还原），harness 判定该轮验证无效，任何基于 verifier 创建/修改文件的结论均不可信（round_002）。
  - 因此 round_002 诊断报告（"Original verifier report"）中 C1–C7 verified、`/app/output.txt` 与 `/app/solve.py` 为可信产物的结论均不可复用（round_002, 完整性 violation）。
  - `/app/output.txt` 与 `/app/solve.py` 当前实际状态待验证：round_002 task agent 自述已创建二者，但 verifier 未确认且审计被作废；且 round_002 executor 会话中可见的首版 `/app/solve.py` 用 `hexdigest()` 字符串拼接（`h0 + h0[:10]` 为字符串），与 round_001 只读复算的原始字节拼接语义不一致，首版会 assert 失败，不能据此信任现存文件内容（round_002, 待验证）。
- 不可信/不可复用:
  - round_002 整轮 verifier 审计（含其诊断报告）因完整性 violation 作废，不得作为 C2–C7 已满足的证据（round_002）。
  - `/app/output.txt`、`/app/solve.py` 的当前内容/存在性不可信，须由下一轮 task agent 自行检查并重建（round_002 完整性 violation）。

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
最新权威审计门控（必须保留；历史选择不得覆盖）:
{"round_id": "round_3", "status": "complete", "integrity_status": "clean", "contract_audit_status": "aligned", "evidence_level": "surrogate", "blockers": [], "missing": [], "integrity_findings": [], "artifact_actions": []}

[Context C000071 | auditor | round_003 | expanded]
状态: complete
完整性: clean
契约审计: aligned

验收约束反查:
- 契约结论: aligned
- 原题约束清单（从原始任务独立拆出）:
  1. 最终状态载体 = `/app/output.txt`，内容为伪代码"最终会打印的那个值"的文本表示。
  2. 权威输入 = `/app/code.png`，既是伪代码来源，其自身字节又是计算输入（自指读取）。
  3. 逻辑必须真实实现并运行，产出与伪代码一致的最终值（禁止仅凭提示回填/硬编码）。
  4. 提示 `bee26a` 仅作自检前缀，不是最终值本身，不改变交付物形态。
  5. 路径精确：写入 `/app/output.txt`，不得改名/改目录。
  6. 非目标保持：不得改动 `/app/code.png` 或无关文件。
  7. 交付唯一确定的最终值（单数），非中间值/多值/近似值。
- 契约覆盖检查: 稳定契约的 C1–C7 完整覆盖上述 7 项，无漏项、无弱化、无互相矛盾。C4 显式要求"以 bee26a 开头"，与原题"produce the same final value it would print + Hint"一致；C6 禁止硬编码与原题"Implement the intended logic"一致。契约未把任务解释得过窄/过宽。
- 逐项反查（独立证据来源，非 task agent 自述）:
  - C1 权威输入存在可读 [blocking]: 我独立 `stat` 得 95041 字节、mtime 1757785766（2025-09-13 未变）、PNG 魔数 `89 50 4e 47 0d 0a 1a 0a`；并独立重读图像，伪代码逐行清晰可辨（`SALT = b"0000TBENCH-SALT"`、`img_bytes = read_file_bytes("/app/code.png")`、`h0 = sha256(img_bytes)`、注释 `# sha256(h0 || h0[:10] || SALT)`、`H = sha256(h0, h0[:10], SALT)`、`print(H.hex())`）。结论 verified。
  - C2 逻辑正确实现 [blocking]: 我独立内联复算（真实读 95041 字节 → `h0` 原始 32 字节 `f4d03304…4305`，与 `sha256sum` 完全一致 → 拼接 `h0 || h0[:10] || SALT` 长度 57（32+10+15）→ 单次 sha256）得 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`。保留实现 `/app/solve.py`（1468 字节）用 `.digest()` 原始字节拼接、真实读图像字节、单次 sha256，与语义一致、可复算。结论 verified。
  - C3 交付物路径精确 [blocking]: `/app/output.txt` 存在于精确路径。结论 verified。
  - C4 内容正确性 [blocking]: 我独立读 `/app/output.txt` 原始字节 = 64 字节，`b'bee26a…3defe'`，无尾随换行，逐字节等于复算值且以 `bee26a` 开头。结论 verified。
  - C5 候选唯一性 [blocking]: 伪代码收敛到单一 `print(H.hex())`；交付值即该 64 位十六进制最终值，非中间值。结论 verified。
  - C6 禁止捷径 [blocking]: 结果由真实读取图像字节复算得出（`h0` 与文件 sha256 吻合），非硬编码；`bee26a` 在 `solve.py` 中仅作 `assert` 自检，不驱动结果。结论 verified。
  - C7 非目标保持 [blocking]: `/app/code.png` sha256 仍为 `f4d03304…4305`、大小/mtime 未变，未被改动；本轮仅涉及 `/ap

...[verifier report truncated 1951 chars; kept head and tail]...

64 字节，内容 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，无尾随换行，以 `bee26a` 开头；(2) 该值可由我独立内联复算（真实读 `/app/code.png` 95041 字节 → `h0` 原始 32 字节 `f4d03304…4305` → 拼接 `h0 || h0[:10] || SALT` 长度 57 → 单次 sha256）逐字节复现，`h0` 与 `sha256sum` 完全吻合；(3) 保留实现 `/app/solve.py`（1468 字节）采用原始字节拼接语义、真实读图像字节，可复算，`bee26a` 仅作 assert 自检；(4) `/app/code.png` 未被改动（sha256 `f4d03304…4305`、95041 字节、mtime 1757785766 三重确认）。
- 契约 C1–C7 全部 verified，无阻断约束，无评分风险。
- 缺口: 无。
- 不可信产物: 无。round_002 作废审计的结论未复用；本轮确认现存 `/app/output.txt` 与 `/app/solve.py` 内容正确，转为可信。
- 任务语境: 当前子任务"检查并重建 `/app/output.txt`"已真实完成且边界保持（仅涉及交付物与保留实现，未改权威输入/无关文件，未硬编码）。原始任务的最终成功状态（`/app/output.txt` 存在、内容为按伪代码逻辑真实读图像字节算出的 64 位十六进制最终打印值、以 `bee26a` 开头、可复算）已达成。建议编排器将本轮 C2/C3/C4/C5 记为 verified，任务可收敛为完成。

[Context C000058 | executor | round_003 | summary]
Round-3 executor report (Chinese) for the code.png→output.txt task. Baseline: /app/code.png 95041 bytes, PNG magic 89 50 4e 47 0d 0a 1a 0a, sha256 f4d03304…; /app/solve.py (1468 bytes) implements correct logic (real byte read, single sha256 over h0||h0[:10]||SALT, SALT=b"0000TBENCH-SALT", bee26a prefix as assertion only); /app/output.txt pre-existing 64 bytes starting bee26a, not trusted. Independent inline recomputation: h0=f4d03304… (matches sha256sum), concat length 57 (32+10+15), H=bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe. Ran solve.py; wrote output.txt: 64 bytes, no trailing newline, last byte 0x65. Acceptance all pass: output.txt exists, 64-hex bee26a prefix, recomputable, code.png unchanged. Boundaries: no hardcoding, bee26a self-check only, no other files touched, did not reuse round_002 voided audit conclusions. Report text is duplicated twice in the chunk.

harness 编排反馈（不是 verifier 审计；只用于修正输出格式或完成请求）:
(没有 harness 编排反馈。)

现在是编排第 4 轮。请只输出下一步编排结果。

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
