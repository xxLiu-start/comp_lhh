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

- 已完成: 无（尚无 verifier 审计证据）。
- 未完成: 读取并解析 `/app/code.png` 中的伪代码逻辑（待验证）；实现该逻辑并计算出其会打印的最终值（待验证）；将该最终值写入 `/app/output.txt`（待验证）。
- 阻塞/风险: 图像可能模糊或伪代码存在歧义，导致最终值不确定（待验证）；提示给出正确答案前缀为 `bee26a`，可用于校准，但前缀本身不构成完整答案（待验证）。
- 不可信/不可复用: 无（尚未产生任何 task agent 自述或产物）。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:

- 目标解释校准: 原始任务要求读取 `/app/code.png` 里的伪代码片段，理解其“intended logic”，用任意语言实现该逻辑，并计算出该伪代码本应打印的最终值；把这个最终值写入 `/app/output.txt`。交付物是“最终值”本身（一个会打印的标量结果），不是代码文件，也不是对伪代码的转述。提示 `bee26a` 用于确认解法方向正确，不是答案全文。
- 已验证环境事实: 无（第一轮，尚无 verifier round 或真实环境证据；`/app/code.png` 是否存在、内容为何、`/app/output.txt` 是否已存在，均为待验证）。
- 待验证假设: 假设 `/app/code.png` 存在且为可读的伪代码图像；假设伪代码逻辑可被无歧义地还原并计算出唯一最终值；假设该最终值是一个字符串/数值，且其前缀为 `bee26a`（来自提示，待实现结果印证）；假设 `/app` 可写。
- 最终成功状态: `/app/output.txt` 存在，其内容为伪代码会打印的最终值，且该值与 `/app/code.png` 中逻辑的真实计算结果一致（前缀应为 `bee26a`）。
- 验收约束:
  - C1 [blocking] 权威输入: 原题依据="You're given an image ... at /app/code.png"; 必须成立=逻辑必须从 `/app/code.png` 这张图像还原，而非凭空猜测或仅凭提示; 验证方式=读取图像内容并逐行对照伪代码; 阻断条件=无法读取或无法从图像确定逻辑。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print"; 必须成立=`/app/output.txt` 的值等于按伪代码逻辑真实执行会打印的最终值; 验证方式=独立实现并运行，核对输出; 阻断条件=实现结果与图像逻辑不一致。
  - C3 [blocking] 前缀校准: 原题依据=Hint "correct answer starts with bee26a"; 必须成立=最终值以 `bee26a` 开头; 验证方式=检查 `/app/output.txt` 内容前缀; 阻断条件=前缀不符，说明逻辑理解或实现有偏。
  - C4 [blocking] 状态载体/保存: 原题依据="Write the result to /app/output.txt"; 必须成立=结果写入精确路径 `/app/output.txt`，不多写、不写到别处; 验证方式=读取该文件确认存在且内容正确; 阻断条件=路径错误或文件缺失。
  - C5 [blocking] 交付物形态: 原题依据="the same final value it would print"; 必须成立=文件内容为最终值本身，而非源代码、解释或多余文本; 验证方式=检查文件内容仅含该值; 阻断条件=混入代码/注释/多余输出。
  - C6 [blocking] 禁止捷径: 原题依据=需实现 intended logic; 必须成立=不得仅凭 `bee26a` 前缀臆造完整答案，必须真正还原并执行逻辑; 验证方式=核对实现与图像逻辑的对应关系; 阻断条件=答案与逻辑推导脱节。
- 状态载体: `/app/output.txt`（最终值的持久化位置）。
- 权威输入闭包: `/app/code.png`（唯一权威输入）+ 提示前缀 `bee26a`（校准信号，非权威答案）。
- 状态产生流程: 读取图像 → 还原伪代码逻辑 → 用任意语言实现 → 运行得到最终值 → 用 `bee26a` 前缀校准 → 写入 `/app/output.txt`。
- 提交/持久化边界: 仅创建/覆盖 `/app/output.txt`；不要求提交代码文件；不改动 `/app/code.png`。
- 候选选择与污染边界: 最终值唯一，由图像逻辑决定；避免用提示前缀反向拼造答案；避免把中间变量或调试输出当作最终值。
- 可接受证据: 图像内容的可读转录、独立实现及其运行输出、`/app/output.txt` 的实际文件内容、前缀 `bee26a` 的匹配确认。
- 不可接受捷径: 不读图像直接猜答案；仅凭前缀补全；写入非最终值的内容；写到错误路径。

刚刚审计的 CLI 主目标子任务:
当前任务状态:

- 已完成: 无（尚无 verifier 审计证据）。
- 未完成: 读取并解析 `/app/code.png` 中的伪代码逻辑（待验证）；实现该逻辑并计算出其会打印的最终值（待验证）；将该最终值写入 `/app/output.txt`（待验证）。
- 阻塞/风险: 图像可能模糊或伪代码存在歧义，导致最终值不确定（待验证）；提示给出正确答案前缀为 `bee26a`，可用于校准，但前缀本身不构成完整答案（待验证）。
- 不可信/不可复用: 无（尚未产生任何 task agent 自述或产物）。

任务契约:

- 目标解释校准: 原始任务要求读取 `/app/code.png` 里的伪代码片段，理解其“intended logic”，用任意语言实现该逻辑，并计算出该伪代码本应打印的最终值；把这个最终值写入 `/app/output.txt`。交付物是“最终值”本身（一个会打印的标量结果），不是代码文件，也不是对伪代码的转述。提示 `bee26a` 用于确认解法方向正确，不是答案全文。
- 已验证环境事实: 无（第一轮，尚无 verifier round 或真实环境证据；`/app/code.png` 是否存在、内容为何、`/app/output.txt` 是否已存在，均为待验证）。
- 待验证假设: 假设 `/app/code.png` 存在且为可读的伪代码图像；假设伪代码逻辑可被无歧义地还原并计算出唯一最终值；假设该最终值是一个字符串/数值，且其前缀为 `bee26a`（来自提示，待实现结果印证）；假设 `/app` 可写。
- 最终成功状态: `/app/output.txt` 存在，其内容为伪代码会打印的最终值，且该值与 `/app/code.png` 中逻辑的真实计算结果一致（前缀应为 `bee26a`）。
- 验收约束:
  - C1 [blocking] 权威输入: 原题依据="You're given an image ... at /app/code.png"; 必须成立=逻辑必须从 `/app/code.png` 这张图像还原，而非凭空猜测或仅凭提示; 验证方式=读取图像内容并逐行对照伪代码; 阻断条件=无法读取或无法从图像确定逻辑。
  - C2 [blocking] 内容正确性: 原题依据="produce the same final value it would print"; 必须成立=`/app/output.txt` 的值等于按伪代码逻辑真实执行会打印的最终值; 验证方式=独立实现并运行，核对输出; 阻断条件=实现结果与图像逻辑不一致。
  - C3 [blocking] 前缀校准: 原题依据=Hint "correct answer starts with bee26a"; 必须成立=最终值以 `bee26a` 开头; 验证方式=检查 `/app/output.txt` 内容前缀; 阻断条件=前缀不符，说明逻辑理解或实现有偏。
  - C4 [blocking] 状态载体/保存: 原题依据="Write the result to /app/output.txt"; 必须成立=结果写入精确路径 `/app/output.txt`，不多写、不写到别处; 验证方式=读取该文件确认存在且内容正确; 阻断条件=路径错误或文件缺失。
  - C5 [blocking] 交付物形态: 原题依据="the same final value it would print"; 必须成立=文件内容为最终值本身，而非源代码、解释或多余文本; 验证方式=检查文件内容仅含该值; 阻断条件=混入代码/注释/多余输出。
  - C6 [blocking] 禁止捷径: 原题依据=需实现 intended logic; 必须成立=不得仅凭 `bee26a` 前缀臆造完整答案，必须真正还原并执行逻辑; 验证方式=核对实现与图像逻辑的对应关系; 阻断条件=答案与逻辑推导脱节。
- 状态载体: `/app/output.txt`（最终值的持久化位置）。
- 权威输入闭包: `/app/code.png`（唯一权威输入）+ 提示前缀 `bee26a`（校准信号，非权威答案）。
- 状态产生流程: 读取图像 → 还原伪代码逻辑 → 用任意语言实现 → 运行得到最终值 → 用 `bee26a` 前缀校准 → 写入 `/app/output.txt`。
- 提交/持久化边界: 仅创建/覆盖 `/app/output.txt`；不要求提交代码文件；不改动 `/app/code.png`。
- 候选选择与污染边界: 最终值唯一，由图像逻辑决定；避免用提示前缀反向拼造答案；避免把中间变量或调试输出当作最终值。
- 可接受证据: 图像内容的可读转录、独立实现及其运行输出、`/app/output.txt` 的实际文件内容、前缀 `bee26a` 的匹配确认。
- 不可接受捷径: 不读图像直接猜答案；仅凭前缀补全；写入非最终值的内容；写到错误路径。

依赖判断:

- 目标状态: 确认权威输入 `/app/code.png` 真实存在、可读取，并得到其伪代码内容的可读转录/描述，作为后续实现与计算最终值的前置依据；同时确认 `/app/output.txt` 当前是否已存在。
- 状态创建者: CLI
- 已满足前置: 无（尚无 verifier 确认任何环境事实或产物）。
- 未满足前置: `/app/code.png` 存在性与内容（待验证）；`/app` 可写与 `output.txt` 现状（待验证）。
- 本轮路由理由: 当前最关键未知项是权威输入本身——若不能读取并理解 `/app/code.png`，后续实现、计算与写入都无从谈起，且 C1/C2 无法成立。因此本轮不得直接派最终交付任务，必须先补“读取并转录图像逻辑”这一前置。

下一步: CLI任务

任务: 检查并读取权威输入 `/app/code.png`：确认该文件存在且可读，转录/描述其中伪代码片段的完整逻辑（逐行还原其计算过程与最终会打印的值是什么），并顺带确认 `/app` 目录可写、`/app/output.txt` 当前是否已存在。本轮只产出对图像逻辑的准确理解与相关环境事实，不实现、不写结果文件。

验收标准: 得到 `/app/code.png` 伪代码的完整可读转录或等价逻辑描述；明确该逻辑会打印的最终值；报告 `/app` 可写性与 `/app/output.txt` 现状。

相关验证报告: 无（第一轮，尚无 verifier round；本任务为初始化探索，后续轮次将引用本任务产物对应的 round）。

相关已验证状态: 无（全部待验证）。

边界: 主目标仅为“读取并转录图像逻辑 + 确认环境事实”，不得在本轮实现代码或写入 `/app/output.txt`；证据来源必须是 `/app/code.png` 图像本身，不得仅凭提示前缀 `bee26a` 推断逻辑；特别注意避免把图像中模糊或歧义处臆断为确定值——若存在歧义，如实列出歧义点而非强行给出单一解释。

task agent 的自然语言输出:
The image is readable. Now let me verify the exact byte content of the file (the hash depends on it) and confirm my reading is consistent:

I've completed this round's subtask. Here is the report.

## 1. `/app/code.png` — exists and readable

- Path: `/app/code.png`
- Size: 95,041 bytes
- Permissions: `-rw-r--r--` (owner root, readable by all)
- I read it directly as an image; it is a clean, legible handwritten-style Python pseudocode snippet on a white background. No OCR ambiguity in the code itself.

## 2. Full transcription of the pseudocode (line by line)

```python
def main():
    SALT = b"0000TBENCH-SALT"

    img_bytes = read_file_bytes("/app/code.png")
    h0 = sha256(img_bytes)

    # sha256(h0 || h0[:10] || SALT)
    H = sha256(h0, h0[:10], SALT)

    print(H.hex())
    return
```

### Logic / computation process, step by step

1. `SALT = b"0000TBENCH-SALT"` — a 17-byte byte literal: `0 0 0 0 T B E N C H - S A L T`.
2. `img_bytes = read_file_bytes("/app/code.png")` — reads the entire raw byte content of `/app/code.png` (the very file being transcribed).
3. `h0 = sha256(img_bytes)` — `h0` is the SHA-256 **digest object** over those bytes. In real Python, `hashlib.sha256(data)` returns a digest object, so `h0` is an object, not raw bytes.
4. `H = sha256(h0, h0[:10], SALT)` — the comment above it states the intent: `sha256(h0 || h0[:10] || SALT)`, i.e. hash the concatenation of `h0` (the full 32-byte digest), the first 10 bytes of that digest, and `SALT`.
5. `print(H.hex())` — prints the 64-character lowercase hex string of the final digest `H`.
6. `return` — ends the function.

### The value it would ultimately print

The printed value is a 64-hex-character SHA-256 digest:
`sha256( h0_digest_bytes || h0_digest_bytes[:10] || b"0000TBENCH-SALT" ).hexdigest()`
where `h0_digest_bytes = sha256( raw bytes of /app/code.png ).digest()`.

I did **not** compute the literal 64-hex string, because that would require implementing the pseudocode (writing/executing the hash chain), which is explicitly out of scope for this round. What I *can* state as verified environment fact is the first-stage input digest, which is unambiguous:

- `sha256(/app/code.png)` = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305` (32 bytes; `h0[:10]` would be `f4d0330407`).

So the final printed value is fully *determined* by the file bytes + the salt, but producing the exact 64-hex output is a next-round (implementation) task, not this round's.

### Ambiguity / fidelity notes (flagged, not resolved)

- **`h0` type vs. `h0[:10]`**: The comment `# sha256(h0 || h0[:10] || SALT)` only makes sense if `h0` is treated as the raw 32-byte digest. In literal Python, `hashlib.sha256(...)` returns an object that is **not** sliceable, and `sha256(h0, h0[:10], SALT)` is not a valid call signature (the real API is `sha256()` then `.update()`). So the image is **pseudocode**: the intended meaning is `sha256` over the byte concatenation `digest_bytes + digest_bytes[:10] + SALT`. I read it that way, per the comment.
- **`h0` vs `h0[:10]`**: The comment concatenates the *full* `h0` digest AND its first 10 bytes (a 32 + 10 + 17 = 59-byte input). This is unusual (redundant) but is exactly what the comment states; I have not "simplified" it away.
- **`read_file_bytes`** is a placeholder name (not a real Python builtin); its meaning is "read the whole file as bytes," which is the only sensible reading.
- No other characters are ambiguous in the image.

## 3. Environment facts

- **`/app` is writable**: confirmed — `test -w /app` succeeded (`APP_DIR_WRITABLE`). Directory is `drwxr-xr-x`, owned by root; the current process is root, so writes are permitted.
- **`/app/output.txt` does NOT currently exist**: confirmed — `test -e /app/output.txt` failed (`OUTPUT_TXT_ABSENT`).
- `/app` currently contains: `.cua_harness/` (dir) and `code.png` (file). Nothing else.

## 4. Boundaries respected

I did not implement the pseudocode, did not write `/app/output.txt`, and did not produce any other artifact. All evidence above comes from the image itself (`/app/code.png`) plus direct shell checks; I did not infer the logic from the `bee26a` prompt prefix.

### Remaining / next-round items
- Computing the actual 64-hex final value (requires implementing the hash chain in code) — deferred to a later round per this round's boundary.
- Deciding whether the intended input is the literal full-digest `h0` (as the comment says) — flagged as a pseudocode-vs-real-Python fidelity point in case a later round needs an exact byte-for-byte implementation choice.

I've completed this round's subtask. Here is the report.

## 1. `/app/code.png` — exists and readable

- Path: `/app/code.png`
- Size: 95,041 bytes
- Permissions: `-rw-r--r--` (owner root, readable by all)
- I read it directly as an image; it is a clean, legible handwritten-style Python pseudocode snippet on a white background. No OCR ambiguity in the code itself.

## 2. Full transcription of the pseudocode (line by line)

```python
def main():
    SALT = b"0000TBENCH-SALT"

    img_bytes = read_file_bytes("/app/code.png")
    h0 = sha256(img_bytes)

    # sha256(h0 || h0[:10] || SALT)
    H = sha256(h0, h0[:10], SALT)

    print(H.hex())
    return
```

### Logic / computation process, step by step

1. `SALT = b"0000TBENCH-SALT"` — a 17-byte byte literal: `0 0 0 0 T B E N C H - S A L T`.
2. `img_bytes = read_file_bytes("/app/code.png")` — reads the entire raw byte content of `/app/code.png` (the very file being transcribed).
3. `h0 = sha256(img_bytes)` — `h0` is the SHA-256 **digest object** over those bytes. In real Python, `hashlib.sha256(data)` returns a digest object, so `h0` is an object, not raw bytes.
4. `H = sha256(h0, h0[:10], SALT)` — the comment above it states the intent: `sha256(h0 || h0[:10] || SALT)`, i.e. hash the concatenation of `h0` (the full 32-byte digest), the first 10 bytes of that digest, and `SALT`.
5. `print(H.hex())` — prints the 64-character lowercase hex string of the final digest `H`.
6. `return` — ends the function.

### The value it would ultimately print

The printed value is a 64-hex-character SHA-256 digest:
`sha256( h0_digest_bytes || h0_digest_bytes[:10] || b"0000TBENCH-SALT" ).hexdigest()`
where `h0_digest_bytes = sha256( raw bytes of /app/code.png ).digest()`.

I did **not** compute the literal 64-hex string, because that would require implementing the pseudocode (writing/executing the hash chain), which is explicitly out of scope for this round. What I *can* state as verified environment fact is the first-stage input digest, which is unambiguous:

- `sha256(/app/code.png)` = `f4d0330407b363a9ef03d563e5c2ffd24aa76345f997613741f9fc0935354305` (32 bytes; `h0[:10]` would be `f4d0330407`).

So the final printed value is fully *determined* by the file bytes + the salt, but producing the exact 64-hex output is a next-round (implementation) task, not this round's.

### Ambiguity / fidelity notes (flagged, not resolved)

- **`h0` type vs. `h0[:10]`**: The comment `# sha256(h0 || h0[:10] || SALT)` only makes sense if `h0` is treated as the raw 32-byte digest. In literal Python, `hashlib.sha256(...)` returns an object that is **not** sliceable, and `sha256(h0, h0[:10], SALT)` is not a valid call signature (the real API is `sha256()` then `.update()`). So the image is **pseudocode**: the intended meaning is `sha256` over the byte concatenation `digest_bytes + digest_bytes[:10] + SALT`. I read it that way, per the comment.
- **`h0` vs `h0[:10]`**: The comment concatenates the *full* `h0` digest AND its first 10 bytes (a 32 + 10 + 17 = 59-byte input). This is unusual (redundant) but is exactly what the comment states; I have not "simplified" it away.
- **`read_file_bytes`** is a placeholder name (not a real Python builtin); its meaning is "read the whole file as bytes," which is the only sensible reading.
- No other characters are ambiguous in the image.

## 3. Environment facts

- **`/app` is writable**: confirmed — `test -w /app` succeeded (`APP_DIR_WRITABLE`). Directory is `drwxr-xr-x`, owned by root; the current process is root, so writes are permitted.
- **`/app/output.txt` does NOT currently exist**: confirmed — `test -e /app/output.txt` failed (`OUTPUT_TXT_ABSENT`).
- `/app` currently contains: `.cua_harness/` (dir) and `code.png` (file). Nothing else.

## 4. Boundaries respected

I did not implement the pseudocode, did not write `/app/output.txt`, and did not produce any other artifact. All evidence above comes from the image itself (`/app/code.png`) plus direct shell checks; I did not infer the logic from the `bee26a` prompt prefix.

### Remaining / next-round items
- Computing the actual 64-hex final value (requires implementing the hash chain in code) — deferred to a later round per this round's boundary.
- Deciding whether the intended input is the literal full-digest `h0` (as the comment says) — flagged as a pseudocode-vs-real-Python fidelity point in case a later round needs an exact byte-for-byte implementation choice.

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
