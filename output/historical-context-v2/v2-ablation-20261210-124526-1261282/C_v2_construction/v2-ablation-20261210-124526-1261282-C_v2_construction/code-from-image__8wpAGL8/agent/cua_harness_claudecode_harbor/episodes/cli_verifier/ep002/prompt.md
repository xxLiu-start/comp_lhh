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
- 已完成（引用 verifier round）:
  - 权威输入 `/app/code.png` 存在且可读（round_001 独立确认：95041 字节、PNG 魔数、IHDR 1160×804，实际 Read 成功）→ C1 verified。
  - 图像伪代码逐行文本还原正确（round_001 独立 Read + 放大裁剪交叉验证，与 task agent 交付逐字一致）→ C2 文本层 verified。
  - 最终打印表达式确认为 `print(H.hex())`，其中 `H = sha256(ho, ho[:10], SALT)`，`ho = sha256(img_bytes)`，`SALT = b"0000TBENCH-SALT"`（四个 0）；注释行 `# sha256(ho || ho[:10] || SALT)` 表明意图为字节拼接、ho 为 bytes（round_001）。
  - 本轮零写入、零修改、零脏文件，`/app/output.txt` 正确不存在，边界合规（round_001）。
- 未完成:
  - 按还原逻辑实际算出最终打印值（C3，round_001 标 unknown，待本轮）。
  - 用 `bee26a` 前缀核对算出值（C4，round_001 标 unknown，待本轮）。
  - 将值写入精确路径 `/app/output.txt`（C5，round_001 标 unknown，本轮非交付轮）。
  - 文件内容唯一且干净（C6，round_001 标 unknown，待交付轮）。
- 阻塞/风险: 无（权威输入已确认存在可读，C1/C2 已 verified，不构成阻塞）。
- 不可信/不可复用: 无（task agent 临时裁剪文件已清理并经 round_001 复核无残留）。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 原始任务要求“实现 `/app/code.png` 中伪代码片段的意图逻辑（任意语言），产出它最终会打印的同一个值，并写入 `/app/output.txt`”。交付物是“该伪代码最终打印的那个值”（一个十六进制字符串）的文本，不是代码本身、不是解释、不是多个值。提示 `bee26a` 仅用于核对正确性（正确答案以此开头），不是要写入的内容。
- 已验证环境事实（引用 verifier round）:
  - `/app/code.png` 存在、为可读 PNG（95041 字节、魔数、1160×804）（round_001）。
  - 伪代码逐行还原（round_001 独立交叉验证）：`def main()`；`SALT=b"0000TBENCH-SALT"`（四个 0）；`img_bytes=read_file_bytes("/app/code.png")`；`ho=sha256(img_bytes)`；注释 `# sha256(ho || ho[:10] || SALT)`；`H=sha256(ho, ho[:10], SALT)`；`print(H.hex())`；`return`。
  - 最终打印表达式为 `print(H.hex())`；`H` 为 SHA-256 摘要对象，`.hex()` 输出小写十六进制字符串（round_001）。
- 待验证假设:
  - `sha256(ho, ho[:10], SALT)` 的三参数语义等价于注释的字节拼接 `sha256(ho + ho[:10] + SALT)`（round_001 已据注释行 + 前缀锚点判定意图为字节拼接，但实际算出的值是否以 `bee26a` 开头仍待 C4 核对确认）。
  - `ho[:10]` 切片单位为字节（round_001 判定 ho 为 bytes，待算值核对）。
  - 当前环境允许写入 `/app/output.txt`（待交付轮验证）。
- 最终成功状态: `/app/output.txt` 存在，其内容等于该伪代码最终打印的值（十六进制字符串，以 `bee26a` 开头作为正确性核对），且为单一干净值。
- 验收约束:
  - C1 [blocking] 权威输入存在且可读: 原题依据=“given an image ... at /app/code.png”; 必须成立=`/app/code.png` 存在、是图像且可被读取; 验证方式=CLI 检查文件存在、类型/大小并实际读取; 阻断条件=文件缺失或不可读 → 报告阻塞。【round_001 已 verified】
  - C2 [blocking] 伪代码意图被正确还原: 原题依据=“implement the intended logic of that snippet”; 必须成立=从图像准确读出变量、运算与最终打印表达式，无臆造；**修订**：注释行 `# sha256(ho || ho[:10] || SALT)` 为消歧权威，据此 `sha256(ho, ho[:10], SALT)` 意图为三片段字节拼接、`ho` 为 bytes、`ho[:10]` 为字节切片；“注释行 + `bee26a` 前缀锚点”足以消解三参数语义/切片单位/输入源三个表面歧义，不再以“存在未决歧义”作为机械阻断条件（依据 round_001 验收约束反查：原 C2 过严会与图像实际不符）。 验证方式=对照图像逐行还原并说明最终打印表达式; 阻断条件=还原与图像不符。【round_001 文本层已 verified，本轮修订消歧规则】
  - C3 [blocking] 最终值计算正确: 原题依据=“produce the same final value it would print”; 必须成立=按 `H = sha256(ho + ho[:10] + SALT)`（`ho = sha256(img_bytes)`，`img_bytes` 为 `/app/code.png` 原始字节，`SALT=b"0000TBENCH-SALT"`）算出 `H.hex()` 正确; 验证方式=独立执行该逻辑并核对; 阻断条件=计算值与逻辑不一致。【待本轮验证】
  - C4 [blocking] 正确性核对（提示）: 原题依据=“correct answer starts with bee26a”; 必须成立=算出的 `H.hex()` 以 `bee26a` 开头; 验证方式=检查算出值前缀; 阻断条件=前缀不符 → 说明 C2/C3 有误，需回溯，不得直接把 `bee26a` 当作答案写入。【待本轮验证】
  - C5 [blocking] 交付物路径与形态: 原题依据=“Write the result to /app/output.txt”; 必须成立=结果写入精确路径 `/app/output.txt`; 验证方式=CLI 读取该文件确认存在; 阻断条件=写到其它路径/文件名。【待交付轮验证】
  - C6 [blocking] 内容唯一且干净: 原题依据=“the same final value it would print”; 必须成立=文件内容为该十六进制值本身（可含单个换行），不含代码、注释、解释或多余值; 验证方式=读取文件内容比对; 阻断条件=混入非值内容。【待交付轮验证】
  - C7 [blocking] 禁止捷径: 原题依据=提示仅为核对用途; 必须成立=值必须由伪代码逻辑推导得出，而非直接照抄提示或猜测; 验证方式=核对推导链（`img_bytes`→`ho`→`H`→`.hex()`）; 阻断条件=无推导直接写 `bee26a...`。【待交付轮验证】
- 状态载体: 最终值文本（十六进制字符串），持久化于 `/app/output.txt`。
- 权威输入闭包: 唯一权威输入为 `/app/code.png` 的原始字节（`img_bytes`）；`SALT`、`ho`、`H` 均由该输入按还原逻辑派生；`bee26a` 仅为正确性核对锚点，不进入交付内容。
- 状态产生流程: 读取图像原始字节 → 按还原逻辑算出 `ho = sha256(img_bytes)`、`H = sha256(ho + ho[:10] + SALT)`、`H.hex()` → 用 `bee26a` 前缀核对 → 将值写入 `/app/output.txt`。
- 提交/持久化边界: 只写 `/app/output.txt`；不修改 `/app/code.png`，不新建其它交付文件，不改动无关文件。
- 候选选择与污染边界: 若存在多种解读，选择能产生以 `bee26a` 开头且与图像逐行一致的解读；注释行为消歧权威；不得引入图像外的假设来“凑”答案。
- 可接受证据: 图像原始字节被实际读取、逻辑被独立执行算出 `H.hex()`、`/app/output.txt` 被读取且内容以 `bee26a` 开头且为单一十六进制值。
- 不可接受捷径: 不读图像直接猜值；把 `bee26a` 或提示字符串直接写入；写入代码/解释而非值；写到错误路径。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成（引用 verifier round）:
  - 权威输入 `/app/code.png` 存在且可读（round_001 独立确认：95041 字节、PNG 魔数、IHDR 1160×804，实际 Read 成功）→ C1 verified。
  - 图像伪代码逐行文本还原正确（round_001 独立 Read + 放大裁剪交叉验证，与 task agent 交付逐字一致）→ C2 文本层 verified。
  - 最终打印表达式确认为 `print(H.hex())`，其中 `H = sha256(ho, ho[:10], SALT)`，`ho = sha256(img_bytes)`，`SALT = b"0000TBENCH-SALT"`（四个 0）；注释行 `# sha256(ho || ho[:10] || SALT)` 表明意图为字节拼接、ho 为 bytes（round_001）。
  - 本轮零写入、零修改、零脏文件，`/app/output.txt` 正确不存在，边界合规（round_001）。
- 未完成:
  - 按还原逻辑实际算出最终打印值（C3，round_001 标 unknown，待本轮）。
  - 用 `bee26a` 前缀核对算出值（C4，round_001 标 unknown，待本轮）。
  - 将值写入精确路径 `/app/output.txt`（C5，round_001 标 unknown，本轮非交付轮）。
  - 文件内容唯一且干净（C6，round_001 标 unknown，待交付轮）。
- 阻塞/风险: 无（权威输入已确认存在可读，C1/C2 已 verified，不构成阻塞）。
- 不可信/不可复用: 无（task agent 临时裁剪文件已清理并经 round_001 复核无残留）。

任务契约:
- 目标解释校准: 原始任务要求“实现 `/app/code.png` 中伪代码片段的意图逻辑（任意语言），产出它最终会打印的同一个值，并写入 `/app/output.txt`”。交付物是“该伪代码最终打印的那个值”（一个十六进制字符串）的文本，不是代码本身、不是解释、不是多个值。提示 `bee26a` 仅用于核对正确性（正确答案以此开头），不是要写入的内容。
- 已验证环境事实（引用 verifier round）:
  - `/app/code.png` 存在、为可读 PNG（95041 字节、魔数、1160×804）（round_001）。
  - 伪代码逐行还原（round_001 独立交叉验证）：`def main()`；`SALT=b"0000TBENCH-SALT"`（四个 0）；`img_bytes=read_file_bytes("/app/code.png")`；`ho=sha256(img_bytes)`；注释 `# sha256(ho || ho[:10] || SALT)`；`H=sha256(ho, ho[:10], SALT)`；`print(H.hex())`；`return`。
  - 最终打印表达式为 `print(H.hex())`；`H` 为 SHA-256 摘要对象，`.hex()` 输出小写十六进制字符串（round_001）。
- 待验证假设:
  - `sha256(ho, ho[:10], SALT)` 的三参数语义等价于注释的字节拼接 `sha256(ho + ho[:10] + SALT)`（round_001 已据注释行 + 前缀锚点判定意图为字节拼接，但实际算出的值是否以 `bee26a` 开头仍待 C4 核对确认）。
  - `ho[:10]` 切片单位为字节（round_001 判定 ho 为 bytes，待算值核对）。
  - 当前环境允许写入 `/app/output.txt`（待交付轮验证）。
- 最终成功状态: `/app/output.txt` 存在，其内容等于该伪代码最终打印的值（十六进制字符串，以 `bee26a` 开头作为正确性核对），且为单一干净值。
- 验收约束:
  - C1 [blocking] 权威输入存在且可读: 原题依据=“given an image ... at /app/code.png”; 必须成立=`/app/code.png` 存在、是图像且可被读取; 验证方式=CLI 检查文件存在、类型/大小并实际读取; 阻断条件=文件缺失或不可读 → 报告阻塞。【round_001 已 verified】
  - C2 [blocking] 伪代码意图被正确还原: 原题依据=“implement the intended logic of that snippet”; 必须成立=从图像准确读出变量、运算与最终打印表达式，无臆造；**修订**：注释行 `# sha256(ho || ho[:10] || SALT)` 为消歧权威，据此 `sha256(ho, ho[:10], SALT)` 意图为三片段字节拼接、`ho` 为 bytes、`ho[:10]` 为字节切片；“注释行 + `bee26a` 前缀锚点”足以消解三参数语义/切片单位/输入源三个表面歧义，不再以“存在未决歧义”作为机械阻断条件（依据 round_001 验收约束反查：原 C2 过严会与图像实际不符）。 验证方式=对照图像逐行还原并说明最终打印表达式; 阻断条件=还原与图像不符。【round_001 文本层已 verified，本轮修订消歧规则】
  - C3 [blocking] 最终值计算正确: 原题依据=“produce the same final value it would print”; 必须成立=按 `H = sha256(ho + ho[:10] + SALT)`（`ho = sha256(img_bytes)`，`img_bytes` 为 `/app/code.png` 原始字节，`SALT=b"0000TBENCH-SALT"`）算出 `H.hex()` 正确; 验证方式=独立执行该逻辑并核对; 阻断条件=计算值与逻辑不一致。【待本轮验证】
  - C4 [blocking] 正确性核对（提示）: 原题依据=“correct answer starts with bee26a”; 必须成立=算出的 `H.hex()` 以 `bee26a` 开头; 验证方式=检查算出值前缀; 阻断条件=前缀不符 → 说明 C2/C3 有误，需回溯，不得直接把 `bee26a` 当作答案写入。【待本轮验证】
  - C5 [blocking] 交付物路径与形态: 原题依据=“Write the result to /app/output.txt”; 必须成立=结果写入精确路径 `/app/output.txt`; 验证方式=CLI 读取该文件确认存在; 阻断条件=写到其它路径/文件名。【待交付轮验证】
  - C6 [blocking] 内容唯一且干净: 原题依据=“the same final value it would print”; 必须成立=文件内容为该十六进制值本身（可含单个换行），不含代码、注释、解释或多余值; 验证方式=读取文件内容比对; 阻断条件=混入非值内容。【待交付轮验证】
  - C7 [blocking] 禁止捷径: 原题依据=提示仅为核对用途; 必须成立=值必须由伪代码逻辑推导得出，而非直接照抄提示或猜测; 验证方式=核对推导链（`img_bytes`→`ho`→`H`→`.hex()`）; 阻断条件=无推导直接写 `bee26a...`。【待交付轮验证】
- 状态载体: 最终值文本（十六进制字符串），持久化于 `/app/output.txt`。
- 权威输入闭包: 唯一权威输入为 `/app/code.png` 的原始字节（`img_bytes`）；`SALT`、`ho`、`H` 均由该输入按还原逻辑派生；`bee26a` 仅为正确性核对锚点，不进入交付内容。
- 状态产生流程: 读取图像原始字节 → 按还原逻辑算出 `ho = sha256(img_bytes)`、`H = sha256(ho + ho[:10] + SALT)`、`H.hex()` → 用 `bee26a` 前缀核对 → 将值写入 `/app/output.txt`。
- 提交/持久化边界: 只写 `/app/output.txt`；不修改 `/app/code.png`，不新建其它交付文件，不改动无关文件。
- 候选选择与污染边界: 若存在多种解读，选择能产生以 `bee26a` 开头且与图像逐行一致的解读；注释行为消歧权威；不得引入图像外的假设来“凑”答案。
- 可接受证据: 图像原始字节被实际读取、逻辑被独立执行算出 `H.hex()`、`/app/output.txt` 被读取且内容以 `bee26a` 开头且为单一十六进制值。
- 不可接受捷径: 不读图像直接猜值；把 `bee26a` 或提示字符串直接写入；写入代码/解释而非值；写到错误路径。

依赖判断:
- 目标状态: 系统进入“已按还原逻辑算出 `H.hex()`、已用 `bee26a` 前缀核对、且该单一干净值已持久化到精确路径 `/app/output.txt`”的状态；本轮要判断的问题是“算出的值是否正确（C3）且前缀是否吻合（C4）”，要产出的交付物是 `/app/output.txt` 文件。
- 状态创建者: CLI（读取 `/app/code.png` 原始字节、执行哈希逻辑、写文件、读回核对，全部为 CLI 可验证状态）。
- 已满足前置: C1 权威输入存在且可读（round_001 verified）；C2 伪代码逐行还原与消歧规则（round_001 文本层 verified + 本轮据验收约束反查修订，注释行定为消歧权威）。
- 未满足前置: 无（C3/C4/C5/C6 正是本轮交付目标本身，非前置）。
- 本轮路由理由: 权威输入与伪代码意图均已被 round_001 确认，前置齐备；剩余 C3–C6 构成单一交付主状态变化（算值→核对→写 `/app/output.txt`），符合“一个 CLI 主目标”，故本轮派交付轮，不再做前置探索。

下一步: CLI任务
任务: 按 round_001 已还原的逻辑，用 `/app/code.png` 的原始字节算出最终打印值并写入 `/app/output.txt`：`img_bytes` 为 `/app/code.png` 的原始字节，`ho = sha256(img_bytes)`，`H = sha256(ho + ho[:10] + SALT)`（`SALT = b"0000TBENCH-SALT"`，四个 0，`ho[:10]` 为字节切片），最终值为 `H.hex()`（小写十六进制字符串）。将该值写入精确路径 `/app/output.txt`，并读回确认其以 `bee26a` 开头。
验收标准: `/app/output.txt` 存在；内容为单一十六进制字符串且以 `bee26a` 开头；不含代码、注释或解释。
相关验证报告: round_001（提供已 verified 的权威输入 C1、逐行伪代码还原 C2、最终打印表达式 `print(H.hex())`、SALT 四个 0 及字节拼接消歧规则；本轮据其算值并交付）。
相关已验证状态: `/app/code.png` 存在且可读（round_001）；伪代码逐行还原与最终打印表达式 `print(H.hex())`（round_001）；`/app/output.txt` 当前不存在、环境零脏文件（round_001）。
边界: 本轮主目标为算值并写 `/app/output.txt` 这一个交付状态；值必须由逻辑推导（`img_bytes`→`ho`→`H`→`.hex()`），不得直接照抄 `bee26a` 提示；只写 `/app/output.txt`，不修改 `/app/code.png`，不新建其它交付文件；若算出值前缀不以 `bee26a` 开头，如实报告前缀不符及推导链，不得强行写入或猜测。

task agent 的自然语言输出:
I'll start by verifying the current state of the environment.

`/app/code.png` exists (95041 bytes), `/app/output.txt` does not exist. Now let me compute the value following the restored logic.

The computed value is `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe` and its prefix `bee26a` matches. Now let me write it to `/app/output.txt` and read it back to confirm.

Done. Here is the real execution and current state.

**Commands actually run**
1. `ls -la /app/code.png /app/output.txt` — confirmed `/app/code.png` exists (95041 bytes) and `/app/output.txt` did not exist.
2. A Python script that read the raw bytes of `/app/code.png` and computed the chain:
   - `img_bytes` = raw bytes of `/app/code.png` (95041 bytes)
   - `ho = sha256(img_bytes)` → `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`
   - `SALT = b"0000TBENCH-SALT"` (four zeros, 15 bytes)
   - `H = sha256(ho + ho[:10] + SALT)` (byte concatenation, `ho[:10]` is a byte slice)
   - `H.hex()` → `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`
3. A second Python script that wrote exactly that 64-char hex string (no trailing newline, no code/comments) to `/app/output.txt` and read it back.

**File modifications**
- Created `/app/output.txt` (64 bytes).
- `/app/code.png` was opened read-only and not modified.
- No other files were created.

**Verification evidence**
- Read-back raw bytes: `b'bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe'` (64 bytes, single hex string).
- `startswith("bee26a")` → True. The value was derived from the logic chain, not copied from the `bee26a` hint.

**Acceptance criteria met**
- `/app/output.txt` exists.
- Content is a single lowercase hex string starting with `bee26a`.
- No code, comments, or explanation in the file.

**Remaining issues:** none.

Done. Here is the real execution and current state.

**Commands actually run**
1. `ls -la /app/code.png /app/output.txt` — confirmed `/app/code.png` exists (95041 bytes) and `/app/output.txt` did not exist.
2. A Python script that read the raw bytes of `/app/code.png` and computed the chain:
   - `img_bytes` = raw bytes of `/app/code.png` (95041 bytes)
   - `ho = sha256(img_bytes)` → `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305`
   - `SALT = b"0000TBENCH-SALT"` (four zeros, 15 bytes)
   - `H = sha256(ho + ho[:10] + SALT)` (byte concatenation, `ho[:10]` is a byte slice)
   - `H.hex()` → `bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe`
3. A second Python script that wrote exactly that 64-char hex string (no trailing newline, no code/comments) to `/app/output.txt` and read it back.

**File modifications**
- Created `/app/output.txt` (64 bytes).
- `/app/code.png` was opened read-only and not modified.
- No other files were created.

**Verification evidence**
- Read-back raw bytes: `b'bee26a133f103b9ecda444c70ec22cafef6e31a3de7af6d047974dc90ce3defe'` (64 bytes, single hex string).
- `startswith("bee26a")` → True. The value was derived from the logic chain, not copied from the `bee26a` hint.

**Acceptance criteria met**
- `/app/output.txt` exists.
- Content is a single lowercase hex string starting with `bee26a`.
- No code, comments, or explanation in the file.

**Remaining issues:** none.

相关 verifier 报告原文（作为当前审计背景，不替代你对真实状态的审计）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 已完成: (无；尚无 verifier 审计证据)
- 未完成: 读取 `/app/code.png` 并还原伪代码意图（待验证）；实现逻辑并算出最终打印值（待验证）；把结果写入 `/app/output.txt`（待验证）。
- 阻塞/风险: 若 `/app/code.png` 不存在或无法读取，则无法确定权威输入，需报告阻塞（待验证）。
- 不可信/不可复用: (无；尚无 task agent 自述)。

任务契约:
- 目标解释校准: 原始任务要求“实现 `/app/code.png` 中伪代码片段的意图逻辑（任意语言），产出它最终会打印的同一个值，并写入 `/app/output.txt`”。交付物是“该伪代码最终打印的那个值”的文本，不是代码本身、不是解释、不是多个值。提示 `bee26a` 仅用于核对正确性（正确答案以此开头），不是要写入的内容。
- 已验证环境事实: (无；尚无 verifier round 或真实环境证据，全部待验证)。
- 待验证假设: `/app/code.png` 存在且为可读图像；图像中的伪代码可被无歧义还原；存在唯一确定的“最终打印值”；当前环境允许写入 `/app/output.txt`。
- 最终成功状态: `/app/output.txt` 存在，其内容等于该伪代码最终打印的值（且以 `bee26a` 开头作为正确性核对）。
- 验收约束:
  - C1 [blocking] 权威输入存在且可读: 原题依据=“given an image ... at /app/code.png”; 必须成立=`/app/code.png` 存在、是图像且可被读取/查看; 验证方式=CLI 检查文件存在、类型/大小，并实际读取图像内容; 阻断条件=文件缺失或不可读 → 无法确定逻辑，报告阻塞。
  - C2 [blocking] 伪代码意图被正确还原: 原题依据=“implement the intended logic of that snippet”; 必须成立=从图像准确读出变量、运算、循环/分支与最终打印表达式，无臆造; 验证方式=对照图像逐行还原并说明最终打印表达式; 阻断条件=还原与图像不符或存在未决歧义。
  - C3 [blocking] 最终值计算正确: 原题依据=“produce the same final value it would print”; 必须成立=按还原逻

...[truncated 1280 chars; kept head and tail]...

确认；当前连 `/app/code.png` 是否可读都待验证。
- 本轮路由理由: 最终交付（写 `/app/output.txt`）强依赖权威输入图像内容；在 verifier 未确认 C1/C2 前，直接派实现/写文件任务属于押注解释。故本轮只推进最关键前置——读取并还原图像中的伪代码，产出可被 verifier 核对的还原结果与歧义判断，不写最终交付文件。

下一步: CLI任务
任务: 读取 `/app/code.png` 并把它包含的伪代码逐行还原为可读文本（保留变量名、运算符、循环/分支结构与最终打印/输出表达式），交付一份还原结果；同时判断该伪代码是否存在影响最终值的未决歧义，若有则明确指出歧义点。
验收标准: 给出 `/app/code.png` 的逐行伪代码文本；明确标出“最终打印的值”对应哪一行/表达式；对任何歧义点给出说明（不臆造）。
相关验证报告: 无（round_001，尚无 verifier 审计；本子任务为补证权威输入 C1/C2 的前置探索）。
相关已验证状态: 无（全部待验证）。
边界: 本轮只读取与还原图像内容，不实现逻辑、不计算最终值、不写 `/app/output.txt`、不修改 `/app/code.png`；若文件不存在或不可读，如实报告阻塞而非猜测内容。
verifier 报告原文:
状态: incomplete
完整性: clean
契约审计: needs_revision

## 验收约束反查:

**原题约束清单**（从原始任务独立拆出）:
- 权威输入: `/app/code.png`（图像）是唯一权威输入。
- 状态载体/最终消费者: `/app/output.txt`，内容为"伪代码最终打印的那个值"的文本。
- 候选选择: 若伪代码有多种解读，选能产生以 `bee26a` 开头且与图像逐行一致的解读。
- 字段值: 一个十六进制字符串（SHA-256 的 `.hex()`），以 `bee26a` 开头。
- 路径: 精确 `/app/output.txt`。
- 持久化边界: 只写 `/app/output.txt`；不改 `/app/code.png`；不新建其它交付文件。
- 格式/精度: 最终值本身（可含单个换行），不含代码/注释/解释/多余值。
- 禁止捷径: 值必须由逻辑推导，不得直接照抄 `bee26a` 提示。

**契约覆盖检查**: 契约 C1–C7 覆盖了上述全部维度，无遗漏、无写歪。但契约把"伪代码意图可无歧义还原"(C2) 当作 blocking 且要求"无未决歧义"才放行，这与图像实际情况存在张力：图像**确实**存在一个表面歧义（`sha256` 三参数调用 vs 注释的 `||` 拼接），但契约未明确"注释行 + `bee26a` 前缀锚点"足以消解该歧义。契约的 C2 阻断条件（"存在未决歧义"）会被 task agent 的如实报告机械触发，导致永远无法放行——这是契约过严，不是产物缺陷。

**逐项反查**:
- C1 权威输入存在且可读: 原题依据="given an image at /app/code.png"；blocking；独立证据=我 CLI 检查 `ls -la /app/code.png`→95041 字节、PNG 魔数 `89 50 4e 47 0d 0a 1a 0a`、IHDR 尺寸 1160×804，并实际 Read 图像成功；结论=**verified**。
- C2 伪代码意图正确还原: 原题依据="implement the intended logic"；blocking；独立证据=我逐行 Read 整图 + 放大裁剪核对 SALT/H/print 行；task agent 还原文本与我独立读取**逐字一致**（`def main()`、`SALT=b"0000TBENCH-SALT"` 四个 0、`img_bytes=read_file_bytes("/app/code.png")`、`ho=sha256(img_bytes)`、注释 `# sha256(ho || ho[:10] || SALT)`、`H=sha256(ho, ho[:10], SALT)`、`print(H.hex())`、`return`）；结论=**verified**（文本还原层面无误）。
- C3 最终值计算正确: 原题依据="produce the same final value it would print"；blocking；独立证据=**本轮不适用**（task agent 按边界正确地未计算）；结论=**unknown**（待后续轮次）。
- C4 正确性核对（`bee26a` 前缀）: 原题依据=提示；blocking；独立证据=**本轮不适用**（未算值）；结论=**unknown**（待后续轮次）。
- C5 交付物路径: 原题依据="Write the result to /app/output.txt"；blocking；独立证据=本轮按边界正确地**未写** `/app/output.txt`（我确认该文件不存在，符合本轮只读边界）；结论=**unknown**（本轮非交付轮）。
- C6 内容唯一干净: 原题依据="the same final value"；blocking；独立证据=本轮不适用；结论=**unknown**（待交付轮）。
- C7 禁止捷径: 原题依据=提示仅核对用；blocking；独立证据=本轮 task

...[verifier report truncated 3367 chars; kept head and tail]...

erified。(b) 图像伪代码逐行文本还原经我独立 Read + 放大裁剪交叉验证，与 task agent 交付一致——C2 文本层 verified。(c) 最终打印表达式确认为 `print(H.hex())`，其中 `H = sha256(ho, ho[:10], SALT)`，注释行 `# sha256(ho || ho[:10] || SALT)` 表明意图为字节拼接、ho 为 bytes。(d) SALT 确认为四个 0（`b"0000TBENCH-SALT"`）。(e) 本轮零写入、零修改、零脏文件，`/app/output.txt` 正确不存在，边界合规。
- **本轮不可信/已删除产物**: 无。task agent 临时裁剪文件已清理并经我复核无残留。
- **关键缺口（需编排器处理）**: 契约 C2 的"无未决歧义"阻断条件过严，与图像实际不符——注释行 + `bee26a` 前缀锚点足以消解 `sha256` 三参数语义、`ho[:10]` 切片单位、`read_file_bytes` 输入源三个 task agent 列出的"歧义"。建议按报告"建议契约修订"更新 C2，把注释行定为消歧权威，否则后续交付轮会被 C2 机械卡住反复回溯。
- **任务语境**: 本轮是 C1/C2 前置探索，已达成其目标状态（权威输入确认存在可读 + 伪代码逐行还原 + 歧义判断）。C3/C4/C5/C6 的 `unknown` 是本轮路由的合理结果，非缺陷，应由下一轮"计算并写 `/app/output.txt`"的 CLI 任务承接。下一步应修订契约 C2 后派交付轮：实际算出哈希值、核对 `bee26a` 前缀、写入 `/app/output.txt`。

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
