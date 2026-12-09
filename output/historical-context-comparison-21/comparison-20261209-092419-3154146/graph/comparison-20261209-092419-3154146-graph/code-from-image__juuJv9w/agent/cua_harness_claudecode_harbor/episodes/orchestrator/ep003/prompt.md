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

上一轮当前任务状态:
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

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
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

--- Round 2 verifier report ---
round_id: round_002
对应子任务:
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
  - 伪代码语义已独立

...[truncated 2672 chars; kept head and tail]...

），使该文件存在、可读且内容精确等于该值。
验收标准: `/app/output.txt` 存在于该精确路径；其内容逐字符等于 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe` 且以 `bee26a` 开头；`/app` 下未新增其它无关文件。
相关验证报告: round_001 —— 该轮独立复现并确认了最终打印值、伪代码语义、`/app/code.png` 事实，且明确记录 `/app/output.txt` 尚未创建，是本轮写入值与路径的直接依据。
相关已验证状态: 最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`（round_001）；`/app/output.txt` 当前不存在（round_001）。
边界: 本轮主目标仅为创建 `/app/output.txt` 并写入上述精确值，不重新识别图片、不改动 `/app/code.png` 或其它文件、不引入额外交付物；写入值必须来自 round_001 已验证结果，不得基于 `bee26a` 前缀重新猜测或改写；特别避免写入多余字符、换行歧义或写到其它路径/文件名。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: aligned

## 验收约束反查:

**原题约束清单**（从原始任务独立拆出）:
1. 权威输入: `/app/code.png` 中的伪代码片段（唯一逻辑来源）
2. 最终状态载体: `/app/output.txt`，内容为伪代码"会打印的最终值"
3. 候选选择: 任意语言实现（any language）
4. 字段值/格式: 最终打印值（64 字符小写 hex，由伪代码语义决定）
5. 校准提示: 正确答案以 `bee26a` 开头（仅作校准，非逻辑来源）
6. 忠实实现: 复现 intended logic，不得简化
7. 禁止捷径: 不得仅凭 `bee26a` 前缀硬编码，须有基于伪代码的实现证据
8. 不多做/不遗漏: 交付物仅为 `output.txt` 中的最终值，无额外文件

**契约覆盖检查**: 稳定任务契约 C1–C6 完整覆盖上述约束，无遗漏、无弱化、无矛盾。C3/C5 正确将 `bee26a` 定位为校准而非来源；C6 覆盖"不多做"。契约与原题一致。

**逐项反查**:

- **C1 交付物存在与路径** [blocking]: 独立证据 — `ls -la /app/` 显示 `-rw-r--r-- 1 root root 64 Dec 9 04:26 output.txt`，位于精确路径 `/app/output.txt`，可读。结论: verified。
- **C2 内容正确性** [blocking]: 独立证据 — `wc -c` = 64 字节（与 64 位 hex 精确一致）；`od -c` 逐字节显示内容以 `e` 结尾、无 `\n` 或任何多余字符；`[ "$(cat /app/output.txt)" = "bee26a...3defe" ]` → CONTENT_MATCH；`head -c 6` = `bee26a`。结论: verified。
- **C3 权威输入闭包** [blocking]: 独立证据 — 本轮从 `/app/code.png` 原始字节独立重算 `sha256(h0 + h0[:10] + b"0000TBENCH-SALT")` = `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，与文件内容完全一致（match: True），证明值确实来源于该图片伪代码语义而非外部猜测。`/app/code.png` SHA256 仍为 `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`，与 round_001 一致，未被改动。结论: verified。
- **C4 忠实实现 intended logic** [blocking]: 独立证据 — 本轮重算严格遵循字节拼接语义 `h0(32B) ‖ h0[:10](10B) ‖ SALT(17B)` → sha256 → 64 字符小写 hex，结果与文件内容逐字符一致。结论: verified。
- **C5 禁止捷径** [blocking]: 独立证据 — 本轮有独立的 hashlib 重算证据（非依赖 task agent 自述或前缀猜测），重算值与文件内容完全匹配，且 round_001 已排除 4 种替代解释。结论: verified。
- **C6 不多做/不遗漏** [blocking]: 独立证据 — `ls -la /app/` 显示目录内仅有 `.cua_harness/`（编排器元数据）、`code.png`、`output.txt`，本轮仅新增 `output.txt`，无其它多余交付物；`code.png` 大小/哈希未变。结论: verified。

**阻断约束**: 无。

**可能评分风险**: 无。native evaluator 最可能检查 `/app/output.txt` 存在、内容等于最终打印值、以 `bee26a` 开头、无多余文件——

...[verifier report truncated 1768 chars; kept head and tail]...

过，最终成功状态已达成。

## 给编排器的状态更新:

本轮新增可信事实:
1. `/app/output.txt` 已创建，存在且可读，位于精确路径，64 bytes，无尾换行。
2. 文件内容逐字符等于最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，以 `bee26a` 开头（独立 CONTENT_MATCH 验证）。
3. 本轮从 `/app/code.png` 原始字节独立重算 `sha256(h0 + h0[:10] + b"0000TBENCH-SALT")`，结果与文件内容完全一致（match: True），再次确认值来源于权威输入伪代码语义。
4. `/app/code.png` 未被改动（SHA256 仍为 `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`）。
5. `/app` 下仅新增 `output.txt`，无其它多余交付物（C6 满足）。

缺口: 无。所有 blocking 验收约束（C1–C6）均已由独立证据验证通过。

不可信产物: 无。

任务语境: 原始任务的最终成功状态已达成——`/app/output.txt` 存在，内容等于伪代码最终打印值 `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`，以 `bee26a` 开头。C1（文件存在）、C2（内容持久化）本轮完成并验证；C3（权威输入闭包）、C4（忠实实现）、C5（禁止捷径）、C6（不多做）均满足。无剩余子任务，无阻塞。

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
