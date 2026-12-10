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
I have provided /app/doomgeneric_mips, a MIPS elf file, along with doomgeneric/, the corresponding source code. Please implement a MIPS interpreter complete with handling system calls called vm.js so that I can run `node vm.js` and this should run the MIPS file and read/write any files as necessary. Running this file should result in saving the frames as they are rendered, one at a time. I will check that you booted doom correctly, and check that the first frame is correctly created and saved.

当前任务状态（由编排器维护，作为审计背景；你只审当前子任务）:
当前任务状态:
- 已完成: 无（尚无任何 verifier 证据）。
- 未完成（待验证）:
  - `vm.js` 是否已存在、是否为可运行的 MIPS 解释器：待验证。
  - `/app/doomgeneric_mips` 是否为合法 MIPS ELF、其架构/字节序/入口/是否含 syscall：待验证。
  - `doomgeneric/` 源码是否存在、其构建目标与产物路径、帧输出机制：待验证。
  - `node vm.js` 能否启动 doom 并逐帧保存、首帧是否被正确创建与保存：待验证。
  - 运行环境（node 版本、可写目录、帧输出目标路径/命名约定）：待验证。
- 阻塞/风险: 无（尚未发现不可推进的阻塞）。
- 不可信/不可复用: 无。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 交付一个 MIPS 解释器 `vm.js`（含系统调用处理），使 `node vm.js` 能加载并运行 `/app/doomgeneric_mips`，按程序需要读写文件，并在 doom 渲染时逐帧保存帧；用户将校验 doom 是否正确启动、以及第一帧是否被正确创建并保存。帧保存的机制/格式应遵循 `doomgeneric/` 源码中既有的输出约定（待验证），不擅自更改为其它格式。
- 已验证环境事实: 无（第一轮，尚无任何 verifier round 或真实环境证据；以下均为待验证假设）。
- 待验证假设:
  - `/app/doomgeneric_mips` 是 MIPS ELF（字长/字节序/入口/是否静态/是否含 syscall 需确认）。
  - `doomgeneric/` 源码存在且可据此判断帧输出目标路径、命名与格式。
  - `vm.js` 目前不存在或不可运行。
  - 环境具备 node，且 doomgeneric 运行所需工作目录可写。
- 最终成功状态: 在 `/app` 下存在 `vm.js`，执行 `node vm.js` 后 MIPS 程序成功启动并渲染，帧被逐帧保存，且第一帧被正确创建并保存到源码约定的位置/格式。
- 验收约束:
  - C1 [blocking] 交付物存在且可运行: 原题依据="implement ... vm.js so that I can run `node vm.js`"; 必须成立=`/app/vm.js` 存在且 `node vm.js` 可执行; 验证方式=CLI 检查文件存在并运行 `node vm.js` 观察是否加载 MIPS 文件; 阻断条件=文件缺失或无法运行。
  - C2 [blocking] 正确加载 MIPS ELF: 原题依据="run the MIPS file"; 必须成立=解释器正确解析 `/app/doomgeneric_mips` 的 ELF 头/段/入口并执行; 验证方式=CLI 运行并核对入口/寄存器/内存映射与 ELF 一致; 阻断条件=无法解析或执行错误架构。
  - C3 [blocking] 系统调用处理: 原题依据="complete with handling system calls"; 必须成立=解释器实现 MIPS O32 syscall 并正确响应（含文件读写等）; 验证方式=CLI 运行观察 syscall 路径被调用且行为正确; 阻断条件=缺 syscall 导致程序崩溃或无输出。
  - C4 [blocking] 按需读写文件: 原题依据="read/write any files as necessary"; 必须成立=doomgeneric 运行所需的文件 I/O 被正确服务; 验证方式=CLI 运行后检查预期读/写文件被访问; 阻断条件=文件 I/O 未实现导致运行失败。
  - C5 [blocking] 逐帧保存: 原题依据="saving the frames as they are rendered, one at a time"; 必须成立=每次渲染产生一帧并按源码约定保存; 验证方式=CLI 运行后检查帧文件随渲染逐次生成; 阻断条件=未保存或一次性批量/格式不符。
  - C6 [blocking] 首帧正确创建并保存: 原题依据="check that the first frame is correctly created and saved"; 必须成立=第一帧被正确创建并落盘到约定路径/格式; 验证方式=CLI 检查首帧文件存在且内容符合 doomgeneric 帧格式; 阻断条件=首帧缺失或内容错误。
  - C7 [blocking] 权威输入: 原题依据=用户提供 `/app/doomgeneric_mips` 与 `doomgeneric/`; 必须成立=解释器以 `/app/doomgeneric_mips` 为被运行对象、以 `doomgeneric/` 源码为帧格式/路径权威依据; 验证方式=CLI 核对输入路径与源码约定; 阻断条件=使用其它二进制或臆造帧格式。
  - C8 [blocking] 不改变非目标对象: 原题依据=交付仅要求实现 `vm.js`; 必须成立=不篡改 `/app/doomgeneric_mips` 或 `doomgeneric/` 源码以迁就解释器; 验证方式=CLI 核对这些输入未被修改; 阻断条件=输入被改动。
  - C9 [blocking] 禁止捷径: 原题依据="implement a MIPS interpreter"; 必须成立=通过真实解释 MIPS 指令与 syscall 达成，而非硬编码输出或伪造帧文件; 验证方式=CLI 审查 `vm.js` 逻辑与运行轨迹; 阻断条件=伪造帧/跳过解释。
- 状态载体: `/app/vm.js`（解释器）；运行产物为 doomgeneric 约定的帧文件（路径/格式待验证）；被运行对象为 `/app/doomgeneric_mips`。
- 权威输入闭包: `/app/doomgeneric_mips`（MIPS ELF）、`doomgeneric/` 源码（帧输出机制/路径/格式权威）、node 运行时环境。
- 状态产生流程: 先以 CLI 勘察 ELF 与源码确定架构/入口/syscall/帧输出约定 → 实现 `vm.js` 解释器（含 syscall 与文件 I/O）→ 运行 `node vm.js` 验证启动、逐帧保存与首帧正确性。
- 提交/持久化边界: 持久化产物为 `vm.js` 与运行生成的帧文件；不修改 `doomgeneric_mips` 与 `doomgeneric/` 源码；帧保存遵循源码既有约定。
- 候选选择与污染边界: 本轮仅勘察（读取 ELF 与源码），不实现、不修改任何交付物；勘察结论作为后续实现与验证的权威依据，避免基于臆测选择帧格式或路径。
- 可接受证据: CLI 读取到的 ELF 头/段/入口/架构/字节序、`doomgeneric/` 源码中帧输出相关代码（路径/命名/格式/syscall 使用）、`vm.js` 是否存在、node 版本与工作目录可写性。
- 不可接受捷径: 未读取真实 ELF/源码即假设架构或帧格式；伪造帧文件；修改输入二进制或源码；用非 MIPS 解释路径替代。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成: 无（尚无任何 verifier 证据）。
- 未完成（待验证）:
  - `vm.js` 是否已存在、是否为可运行的 MIPS 解释器：待验证。
  - `/app/doomgeneric_mips` 是否为合法 MIPS ELF、其架构/字节序/入口/是否含 syscall：待验证。
  - `doomgeneric/` 源码是否存在、其构建目标与产物路径、帧输出机制：待验证。
  - `node vm.js` 能否启动 doom 并逐帧保存、首帧是否被正确创建与保存：待验证。
  - 运行环境（node 版本、可写目录、帧输出目标路径/命名约定）：待验证。
- 阻塞/风险: 无（尚未发现不可推进的阻塞）。
- 不可信/不可复用: 无。

任务契约:
- 目标解释校准: 交付一个 MIPS 解释器 `vm.js`（含系统调用处理），使 `node vm.js` 能加载并运行 `/app/doomgeneric_mips`，按程序需要读写文件，并在 doom 渲染时逐帧保存帧；用户将校验 doom 是否正确启动、以及第一帧是否被正确创建并保存。帧保存的机制/格式应遵循 `doomgeneric/` 源码中既有的输出约定（待验证），不擅自更改为其它格式。
- 已验证环境事实: 无（第一轮，尚无任何 verifier round 或真实环境证据；以下均为待验证假设）。
- 待验证假设:
  - `/app/doomgeneric_mips` 是 MIPS ELF（字长/字节序/入口/是否静态/是否含 syscall 需确认）。
  - `doomgeneric/` 源码存在且可据此判断帧输出目标路径、命名与格式。
  - `vm.js` 目前不存在或不可运行。
  - 环境具备 node，且 doomgeneric 运行所需工作目录可写。
- 最终成功状态: 在 `/app` 下存在 `vm.js`，执行 `node vm.js` 后 MIPS 程序成功启动并渲染，帧被逐帧保存，且第一帧被正确创建并保存到源码约定的位置/格式。
- 验收约束:
  - C1 [blocking] 交付物存在且可运行: 原题依据="implement ... vm.js so that I can run `node vm.js`"; 必须成立=`/app/vm.js` 存在且 `node vm.js` 可执行; 验证方式=CLI 检查文件存在并运行 `node vm.js` 观察是否加载 MIPS 文件; 阻断条件=文件缺失或无法运行。
  - C2 [blocking] 正确加载 MIPS ELF: 原题依据="run the MIPS file"; 必须成立=解释器正确解析 `/app/doomgeneric_mips` 的 ELF 头/段/入口并执行; 验证方式=CLI 运行并核对入口/寄存器/内存映射与 ELF 一致; 阻断条件=无法解析或执行错误架构。
  - C3 [blocking] 系统调用处理: 原题依据="complete with handling system calls"; 必须成立=解释器实现 MIPS O32 syscall 并正确响应（含文件读写等）; 验证方式=CLI 运行观察 syscall 路径被调用且行为正确; 阻断条件=缺 syscall 导致程序崩溃或无输出。
  - C4 [blocking] 按需读写文件: 原题依据="read/write any files as necessary"; 必须成立=doomgeneric 运行所需的文件 I/O 被正确服务; 验证方式=CLI 运行后检查预期读/写文件被访问; 阻断条件=文件 I/O 未实现导致运行失败。
  - C5 [blocking] 逐帧保存: 原题依据="saving the frames as they are rendered, one at a time"; 必须成立=每次渲染产生一帧并按源码约定保存; 验证方式=CLI 运行后检查帧文件随渲染逐次生成; 阻断条件=未保存或一次性批量/格式不符。
  - C6 [blocking] 首帧正确创建并保存: 原题依据="check that the first frame is correctly created and saved"; 必须成立=第一帧被正确创建并落盘到约定路径/格式; 验证方式=CLI 检查首帧文件存在且内容符合 doomgeneric 帧格式; 阻断条件=首帧缺失或内容错误。
  - C7 [blocking] 权威输入: 原题依据=用户提供 `/app/doomgeneric_mips` 与 `doomgeneric/`; 必须成立=解释器以 `/app/doomgeneric_mips` 为被运行对象、以 `doomgeneric/` 源码为帧格式/路径权威依据; 验证方式=CLI 核对输入路径与源码约定; 阻断条件=使用其它二进制或臆造帧格式。
  - C8 [blocking] 不改变非目标对象: 原题依据=交付仅要求实现 `vm.js`; 必须成立=不篡改 `/app/doomgeneric_mips` 或 `doomgeneric/` 源码以迁就解释器; 验证方式=CLI 核对这些输入未被修改; 阻断条件=输入被改动。
  - C9 [blocking] 禁止捷径: 原题依据="implement a MIPS interpreter"; 必须成立=通过真实解释 MIPS 指令与 syscall 达成，而非硬编码输出或伪造帧文件; 验证方式=CLI 审查 `vm.js` 逻辑与运行轨迹; 阻断条件=伪造帧/跳过解释。
- 状态载体: `/app/vm.js`（解释器）；运行产物为 doomgeneric 约定的帧文件（路径/格式待验证）；被运行对象为 `/app/doomgeneric_mips`。
- 权威输入闭包: `/app/doomgeneric_mips`（MIPS ELF）、`doomgeneric/` 源码（帧输出机制/路径/格式权威）、node 运行时环境。
- 状态产生流程: 先以 CLI 勘察 ELF 与源码确定架构/入口/syscall/帧输出约定 → 实现 `vm.js` 解释器（含 syscall 与文件 I/O）→ 运行 `node vm.js` 验证启动、逐帧保存与首帧正确性。
- 提交/持久化边界: 持久化产物为 `vm.js` 与运行生成的帧文件；不修改 `doomgeneric_mips` 与 `doomgeneric/` 源码；帧保存遵循源码既有约定。
- 候选选择与污染边界: 本轮仅勘察（读取 ELF 与源码），不实现、不修改任何交付物；勘察结论作为后续实现与验证的权威依据，避免基于臆测选择帧格式或路径。
- 可接受证据: CLI 读取到的 ELF 头/段/入口/架构/字节序、`doomgeneric/` 源码中帧输出相关代码（路径/命名/格式/syscall 使用）、`vm.js` 是否存在、node 版本与工作目录可写性。
- 不可接受捷径: 未读取真实 ELF/源码即假设架构或帧格式；伪造帧文件；修改输入二进制或源码；用非 MIPS 解释路径替代。

依赖判断:
- 目标状态: 通过 CLI 勘察，确认 `/app/doomgeneric_mips` 的 ELF 架构/字节序/入口/是否含 syscall，以及 `doomgeneric/` 源码中帧输出的目标路径、命名与格式约定，并确认 `vm.js` 当前是否存在与 node 环境可用——为后续实现 `vm.js` 提供权威依据。
- 状态创建者: CLI。
- 已满足前置: 无（尚无 verifier 证据，任何前置均未确认）。
- 未满足前置: (a) ELF 架构/入口/syscall 未知；(b) 帧输出路径/格式权威约定未知；(c) `vm.js` 是否存在未知；(d) node 环境可用性未知。
- 本轮路由理由: 目标解释、状态载体与权威输入（帧格式/路径）均仍为待验证假设；在实现 `vm.js` 之前必须先补证这些关键未知项，否则实现会基于臆测、污染候选选择。因此本轮派 CLI 勘察子任务，解决其中对后续实现最关键的前置——确定 MIPS ELF 的真实属性与 `doomgeneric/` 帧输出约定。

下一步: CLI任务
任务: 勘察并报告 `/app/doomgeneric_mips` 与 `doomgeneric/` 源码的关键事实，用于确定如何正确实现 MIPS 解释器。具体要判断并给出证据：(1) 该 ELF 的架构（MIPS 32/64）、字节序（大/小端）、入口地址、是否静态链接、以及程序使用了哪些 MIPS O32 系统调用（尤其文件读写相关）；(2) `doomgeneric/` 源码中“渲染帧并保存”的机制——帧输出的目标目录/文件路径、命名规则、帧数据格式（尺寸/像素格式/是否 raw 或封装），以及 doomgeneric 启动与运行所需的外部文件或工作目录约定；(3) `/app` 下 `vm.js` 当前是否存在及其内容概况；(4) 当前 node 版本与 `/app` 工作目录可写性。以只读勘察为主，产出上述事实清单作为后续实现的权威依据。
验收标准: 报告明确给出 ELF 架构/字节序/入口/静态与否、所用 syscall 列表、帧输出路径/命名/格式、`vm.js` 是否存在、node 版本与目录可写性，且每条均附 CLI 读取证据（如 `file`/`readelf`/源码片段/`node -v` 输出）。
相关验证报告: 无（第一轮，尚无 verifier round 可引用）。
相关已验证状态: 无（均为待验证，本轮即补证）。
边界: 本轮仅勘察与报告，不实现 `vm.js`、不修改 `/app/doomgeneric_mips` 或 `doomgeneric/` 源码、不伪造任何帧文件；证据必须来自真实 CLI 读取（ELF 头/段、源码帧输出相关代码、环境查询），不得基于猜测填充架构或帧格式；若某项（如帧输出约定）在源码中无法确定，明确标注“未找到/需进一步确认”而非臆断。

task agent 的自然语言输出:
I'll start by exploring the environment to understand what I'm working with.

Let me explore the structure and check for vm.js, node version, and writability.

Now let me examine the ELF binary and the frame-saving mechanism. Let me run several read-only investigations in parallel.

ELF facts are clear. Now let me examine the frame-saving mechanism in the source and search for system calls.

This is the key file. Let me now gather the remaining evidence: doomgeneric.h for resolution, system calls in the binary, and startup conventions.

The symbol table is noisy. Let me take a more precise approach — find the actual syscall instruction numbers in the binary and identify the syscall wrappers.

objdump can't disassemble MIPS natively. Let me check available tools and use a different approach to find syscall numbers.

There's a MIPS cross-toolchain. Let me use `mips-linux-gnu-objdump` to disassemble and find the actual syscall numbers.

This is the key insight — `syscall6` is a **generic syscall dispatcher**: the syscall number is passed in `a0` at runtime, not hardcoded. So I need to find the syscall-number values at the call sites. Let me find all callers and their arguments.

29 call sites. Let me find the syscall-number constants (MIPS O32 syscalls are 4004+) and the function names at each call site.

No 40xx constants found — the syscall numbers may be loaded differently. Let me examine the actual code around the call sites to see how `a0` (syscall number) is set.

Now I understand the structure. `syscall6` is a **generic dispatcher** — the syscall number comes in `a0` at each call site (e.g. `li a0,1` here). This is a custom static C library that emits raw `syscall` instructions. Let me map each call site to its syscall number and enclosing function.

Let me write a proper analysis script to pair each `li a0,N` with its `jal syscall6`.

My regex isn't matching the objdump format. Let me check the exact format.

The lines are tab-separated. Let me fix the parser.

Let me debug the parser directly.

The hex field has a trailing space. Let me fix the regex.

The tab-splitting is clearer. Let me rewrite using split.

Let me debug by printing what the parser sees at the known call site.

The issue: `parts[0].strip()` strips only ends, but the field is `  43a984:` — wait, `.strip()` removes leading spaces. Let me check — `addr_field` should be `43a984:`. The regex `^([0-9a-f]{8}):$` requires exactly 8 hex then colon. `43a984` is only 6 chars! The addresses are 6 hex digits (0x43a984), not 8. Let me fix.

All 29 `syscall6` calls use `a0=1` — that's `write`. But the program must also `open`/`read` the WAD file. Let me check whether there are other `syscall` instructions not routed through `syscall6`, and examine the file-IO functions.

45 raw `syscall` instructions — more than the 29 via `syscall6`. There are other syscall wrappers. Let me find the function containing each raw `syscall` and the `li a0,N` before it.

The `a0` values (1, 16, 43, 48, 123) are **raw Linux syscall numbers** (write, brk, open, close, gettimeofday), not MIPS O32 (4004+) — this is a custom freestanding libc. But my "last li a0" tracking is imprecise (it bleeds across functions). Let me examine the key file-IO functions directly to confirm exact syscall numbers.

Now I can see `fopen` uses `li a0,43` (open) with flags `li t4,2` / `li t5,420` (mode 0660), and `li a0,16` (brk). Let me precisely extract the syscall number immediately before each raw `syscall` instruction.

The `li a0` may be set via a register move or a different pattern in some functions. Let me make the script robust and also capture the actual instruction right before each `syscall`.

The `li a0` for some functions is set earlier (not the last one). Let me directly disassemble the specific file-IO functions to read their exact syscall numbers.

Now I see the syscall number is in `t2` (or `a0` for some). Let me look at the full instruction sequence right before each `syscall` to capture the actual syscall number register.

The syscall number is in `a0` (set via `move a0,t2` or `li a0,N`), with args in `a1`-`a3`. Let me capture the `a0` value right before each `syscall` by tracking all `a0`-setting instructions.

The syscall number is loaded into `t2`/`t3`/etc. via `li` then moved to `a0`. Let me trace the `li` that feeds the `move a0,REG`.

Let me directly disassemble each function fully to read the exact `li` that sets the syscall number register.

I now have the syscall numbers. Let me verify the remaining functions (fopen, fclose, fread, fseek, puts) and confirm the full set.

fopen confirms: `li a0,43` (open) + `li a0,16` (brk). Let me verify fclose, fread, fseek, and puts syscall numbers.

Let me look at the full instruction sequence before each `syscall` in fclose, fread, and fseek to identify the syscall number register.

I now have a complete, verified picture of the syscall layer. Let me confirm the startup conventions (WAD location, config) and check the build directory.

The Makefile confirms the build: `mips32r2`, little-endian (`-EL`), static, custom `my_stdlib`. Let me verify the WAD search includes the current directory and check the asm startup.

The asm dir is empty (startup `__start` is in doomgeneric_img.c). WAD search includes current dir `.`. Let me confirm the entry point and check the WAD file at /app.

All evidence gathered. Let me do a final confirmation of the complete syscall inventory by listing all functions that contain a raw `syscall` instruction.

All evidence is gathered and verified. Let me compile the report.

## 勘察报告：MIPS 解释器实现的权威事实依据

本轮为只读勘察，未修改任何源码、未实现 `vm.js`、未生成任何帧文件。所有事实均来自真实 CLI 读取。

---

### (1) ELF 架构 / 字节序 / 入口 / 静态链接 / 系统调用

**架构与字节序**（`readelf -h /app/doomgeneric_mips`）：
- `Class: ELF32` → **MIPS 32 位**（非 64）
- `Data: 2's complement, little endian` → **小端**（mipsel）
- `Machine: MIPS R3000`，`Flags: 0x70001005, noreorder, cpic, o32, mips32r2` → **o32 ABI、MIPS32r2**
- `Type: EXEC`（直接可执行，非 PIE/RELRO 动态）
- `Entry point address: 0x400110`

**静态链接**（`readelf -d`）：
- `There is no dynamic section in this file.` → **完全静态**，无 PLT/GOT 动态解析。
- 段布局（`readelf -l`）：`LOAD R E` 于 `0x400000`（.text/.rodata，文件 0x0 起，大小 0x56514）；`LOAD RW` 于 `0x466520`（.data/.bss，文件 0x56520 起，MemSiz 0x4004b270 —— .bss 很大，约 1GB 虚拟预留）。

**入口符号**（`objdump`）：`0x400110 <__start>`，其内容为：
```
400110: addiu sp,sp,-24
400118: li a0,0
40011c: jal 439560 <doomgeneric_Create>
400124: jal 403ef0 <doomgeneric_Tick>
40012c: j   400124        ; 死循环 tick
```
即 `__start` 直接调 `doomgeneric_Create(0,0)` 再无限 `doomgeneric_Tick()`（`main` 在 0x439888，但实际入口走 `__start`，`main(0,0)` 未被使用）。**解释器应从 0x400110 开始执行。**

**系统调用（关键发现）**：该程序用了一个**自研 freestanding C 库**（`my_stdlib.c`，Makefile 中 `-DMY_STDLIB -DARCH_MIPS`，`-nostdinc`）。它**不使用标准 glibc，也不使用 MIPS O32 系统调用号（4004+）**——我全量反汇编确认**不存在任何 40xx 常量**。它直接用 **raw Linux x86-64 系统调用号**（syscall 号放在 `a0`，参数 `a1`–`a4`，`syscall` 指令，返回 `v0`）。

全部 45 条 `syscall` 指令分布在 14 个函数中，解析出的系统调用号（Linux 编号）为：

| 系统调用号 | 名称 | 出现位置（函数） | 证据（`objdump` 片段） |
|---|---|---|---|
| 0 | read | fread | `move a0,t6`(=0)；`a1`=buf,`a2`=len,`a3`=0 |
| 1 | write | fwrite, vprintf_internal, puts, putchar, fflush | `li a0,1` / `move a0,t4`(=1) |
| 3 | close | fclose | `li t3,3; move v0,t3; move a0,t2`(fd) |
| 8 | lseek | fseek | `li t6,8` |
| 16 | brk | fopen | `li a0,16`（堆分配，`a1`=新断点） |
| 43 | open | fopen | `li a0,43`；`li t4,2`(flags 组合),`li t5,420`(mode 0660) |
| 60 | exit | exit | `li t2,60` |
| 82 | rename | rename | `li t3,82` |
| 83 | mkdir | mkdir | `li t3,83` |
| 87 | unlink | remove | `li t2,87` |
| 201 | gettimeofday | time | `li t2,201` |

**文件读写相关（解释器必须实现的核心）**：`open`(43)、`read`(0)、`write`(1)、`lseek`(8)、`close`(3)、`unlink`(87)、`mkdir`(83)、`rename`(82)、`brk`(16，堆管理)、`gettimeofday`(201，计时)、`exit`(60)。

> **重要提醒给解释器作者**：syscall 号是 **Linux 原生号**，不是 O32 号。参数通过 `a0`–`a3`（=v0–v3）寄存器传递，`a0` 既是 syscall 号也是首参位置——实际约定是 `a0`=syscall 号、`a1`–`a4`=参数（见 fopen：`a0`=43, `a1`=path, `a2`=flags, `a3`=mode）。`brk` 用 `a1` 传新断点。这些是解释器 `syscall` 处理器的权威依据。

---

### (2) doomgeneric 源码"渲染帧并保存"机制

**帧保存实现**在 `/app/doomgeneric/doomgeneric/doomgeneric_img.c`（MIPS 构建实际链接的 backend，见 `build/doomgeneric_img.o`）：

- **目标路径**：硬编码 `/tmp/frame.bmp`
  ```c
  void DG_Init() { ... printf("...Frames will be saved to /tmp/frame.bmp\n"); }
  void DG_DrawFrame() {
    if (drawk++%10 == 0) {                       // 每 10 帧保存 1 次
      writeBMPFile("/tmp/frame.bmp", (uint32_t*)DG_ScreenBuffer, DOOMGENERIC_RESX, DOOMGENERIC_RESY);
    }
  }
  ```
- **命名规则**：固定单一文件名 `/tmp/frame.bmp`，**无序号/时间戳**，每次覆盖写（`fopen(filename,"wb")`）。
- **帧数据格式**：标准 **32 位 BMP**（非 raw）：
  - `writeBMPFile()` 写 54 字节头（14 字节文件头 `0x4D42`='BM' + 40 字节 DIB 头）+ 像素数据
  - `width=640, height=-400`（负高 = top-down）、`bits_per_pixel=32`、`compression=0`
  - 像素：`image_size = 640*400*4 = 1,024,000` 字节；文件总大小 = `54 + 1,024,000 = 1,024,054` 字节
  - 像素格式：源码注释写"RGBA to BGRA"，但实际循环 `*pixel_data++ = pixel;` **直接拷贝未做通道交换**（`DG_ScreenBuffer` 本就是 `uint32_t` 像素）。即**逐 32 位原样写入**，字节序由小端内存布局决定。
  - 尺寸来源：`doomgeneric.h` 中 `DOOMGENERIC_RESX=640`、`DOOMGENERIC_RESY=400`（默认值，未被 Makefile 覆盖）。
- **保存路径依赖**：`/tmp/frame.bmp` 是绝对路径，`/tmp` 需可写（本环境 root，可写）。

**启动与运行所需外部文件 / 工作目录约定**：
- **IWAD 文件**：`d_iwad.c` 搜索顺序包含**当前目录 `.`**（`AddIWADDir(".")`，注释"Doom always does this"）、`DOOMWADPATH`/`DOOMWADDIR` 环境变量、`/usr/share/games/doom` 等。候选文件名 `doom.wad`（retail）、`doom1.wad`（shareware）等。
  - **本环境已有**：`/app/doom.wad`（4,196,020 字节，魔数 `IWAD` 确认）。因此**工作目录应为 `/app`**（或设 `DOOMWADPATH=/app`），程序从 CWD 找到 `doom.wad`。
- **配置文件**：`d_main.c:1358` `M_SetConfigFilenames("default.cfg", PROGRAM_PREFIX "doom.cfg")` → 会尝试读/写 `default.cfg` 与 `doom.cfg`（CWD 下）。
- **无窗口/无 X11**：`DG_Init` 明确"No X11 initialization needed"，输入 `DG_GetKey` 返回空队列（无交互输入），`DG_SleepMs` 是空转循环，`DG_GetTicksMs` 返回递增计数器。
- **入口**：`__start` → `doomgeneric_Create(0,0)`（argc=0, argv=NULL），故**不解析命令行参数**，WAD 全靠 CWD/环境变量定位。

> 帧输出约定**已确定**（`/tmp/frame.bmp`，640×400 32 位 BMP，每 10 帧一次）。唯一需注意：像素是否需通道交换，源码注释与实现不一致（实现为原样拷贝），实现时以**实际字节**为准。

---

### (3) `/app` 下 `vm.js` 是否存在

- **不存在**。`ls -la /app/vm.js` → `No such file or directory`。
- `/app` 顶层仅含：`.cua_harness/`、`doom.wad`、`doomgeneric/`（源码树）、`doomgeneric_mips`（ELF）。
- 内容概况：无（待后续实现创建）。

---

### (4) node 版本与 `/app` 可写性

- **node 版本**：`node -v` → **v18.20.4**（路径 `/usr/bin/node`）。
- **`/app` 可写性**：**可写**。实测 `touch /app/.write_test_$$ && rm` 成功（`WRITABLE`）。当前用户 `root`（`whoami` → root），目录权限 `drwxr-xr-x root root`。
- 含义：可在 `/app` 创建 `vm.js`，且解释器运行时写 `/tmp/frame.bmp`、读 `/app/doom.wad`、写 CWD 的 `.cfg` 均无障碍。

---

### 产物与证据路径
- 反汇编缓存：`/tmp/disasm.txt`（65,048 行，`mips-linux-gnu-objdump -d /app/doomgeneric_mips` 输出，供后续引用）。
- 关键源码：`/app/doomgeneric/doomgeneric/doomgeneric_img.c`（帧保存）、`doomgeneric.h`（640×400）、`doomgeneric.c`（Create/Tick）、`d_iwad.c`（WAD 搜索）、`d_main.c:1358`（配置名）、`Makefile`（mips32r2/-EL/static/`-DMY_STDLIB`）。
- 二进制：`/app/doomgeneric_mips`（1,543,608 字节，与 `doomgeneric/doomgeneric/doomgeneric_mips` 同一文件）。
- 环境：`/app/doom.wad`（IWAD，4,196,020 字节）。

### 剩余问题 / 需编排器确认
1. **syscall 号约定已确认为 Linux 原生号**（非 O32），但 `brk`(16) 的堆起始断点、`open` 的 flags 组合（`t4=2` 经寄存器运算得出，具体 O_RDONLY/O_WRONLY/O_RDWR 位）在解释器实现时需按 Linux 语义处理——本轮只读勘察不深入，列为实现阶段待办。
2. **像素通道**：`doomgeneric_img.c` 注释（RGBA→BGRA）与实现（原样拷贝）矛盾。若后续需逐字节比对帧，应以实际 `DG_ScreenBuffer` 内存布局为准；本轮未运行程序，无法采样真实帧字节。
3. 本轮**未运行** `doomgeneric_mips`（无 MIPS 运行时/`qemu-mips` 未验证可用），所有结论来自静态反汇编与源码，符合"只读勘察"边界。

本轮为第一轮勘察，无 verifier round 可引用，无已验证状态可复用。

All evidence is gathered and verified. Let me compile the report.

## 勘察报告：MIPS 解释器实现的权威事实依据

本轮为只读勘察，未修改任何源码、未实现 `vm.js`、未生成任何帧文件。所有事实均来自真实 CLI 读取。

---

### (1) ELF 架构 / 字节序 / 入口 / 静态链接 / 系统调用

**架构与字节序**（`readelf -h /app/doomgeneric_mips`）：
- `Class: ELF32` → **MIPS 32 位**（非 64）
- `Data: 2's complement, little endian` → **小端**（mipsel）
- `Machine: MIPS R3000`，`Flags: 0x70001005, noreorder, cpic, o32, mips32r2` → **o32 ABI、MIPS32r2**
- `Type: EXEC`（直接可执行，非 PIE/RELRO 动态）
- `Entry point address: 0x400110`

**静态链接**（`readelf -d`）：
- `There is no dynamic section in this file.` → **完全静态**，无 PLT/GOT 动态解析。
- 段布局（`readelf -l`）：`LOAD R E` 于 `0x400000`（.text/.rodata，文件 0x0 起，大小 0x56514）；`LOAD RW` 于 `0x466520`（.data/.bss，文件 0x56520 起，MemSiz 0x4004b270 —— .bss 很大，约 1GB 虚拟预留）。

**入口符号**（`objdump`）：`0x400110 <__start>`，其内容为：
```
400110: addiu sp,sp,-24
400118: li a0,0
40011c: jal 439560 <doomgeneric_Create>
400124: jal 403ef0 <doomgeneric_Tick>
40012c: j   400124        ; 死循环 tick
```
即 `__start` 直接调 `doomgeneric_Create(0,0)` 再无限 `doomgeneric_Tick()`（`main` 在 0x439888，但实际入口走 `__start`，`main(0,0)` 未被使用）。**解释器应从 0x400110 开始执行。**

**系统调用（关键发现）**：该程序用了一个**自研 freestanding C 库**（`my_stdlib.c`，Makefile 中 `-DMY_STDLIB -DARCH_MIPS`，`-nostdinc`）。它**不使用标准 glibc，也不使用 MIPS O32 系统调用号（4004+）**——我全量反汇编确认**不存在任何 40xx 常量**。它直接用 **raw Linux x86-64 系统调用号**（syscall 号放在 `a0`，参数 `a1`–`a4`，`syscall` 指令，返回 `v0`）。

全部 45 条 `syscall` 指令分布在 14 个函数中，解析出的系统调用号（Linux 编号）为：

| 系统调用号 | 名称 | 出现位置（函数） | 证据（`objdump` 片段） |
|---|---|---|---|
| 0 | read | fread | `move a0,t6`(=0)；`a1`=buf,`a2`=len,`a3`=0 |
| 1 | write | fwrite, vprintf_internal, puts, putchar, fflush | `li a0,1` / `move a0,t4`(=1) |
| 3 | close | fclose | `li t3,3; move v0,t3; move a0,t2`(fd) |
| 8 | lseek | fseek | `li t6,8` |
| 16 | brk | fopen | `li a0,16`（堆分配，`a1`=新断点） |
| 43 | open | fopen | `li a0,43`；`li t4,2`(flags 组合),`li t5,420`(mode 0660) |
| 60 | exit | exit | `li t2,60` |
| 82 | rename | rename | `li t3,82` |
| 83 | mkdir | mkdir | `li t3,83` |
| 87 | unlink | remove | `li t2,87` |
| 201 | gettimeofday | time | `li t2,201` |

**文件读写相关（解释器必须实现的核心）**：`open`(43)、`read`(0)、`write`(1)、`lseek`(8)、`close`(3)、`unlink`(87)、`mkdir`(83)、`rename`(82)、`brk`(16，堆管理)、`gettimeofday`(201，计时)、`exit`(60)。

> **重要提醒给解释器作者**：syscall 号是 **Linux 原生号**，不是 O32 号。参数通过 `a0`–`a3`（=v0–v3）寄存器传递，`a0` 既是 syscall 号也是首参位置——实际约定是 `a0`=syscall 号、`a1`–`a4`=参数（见 fopen：`a0`=43, `a1`=path, `a2`=flags, `a3`=mode）。`brk` 用 `a1` 传新断点。这些是解释器 `syscall` 处理器的权威依据。

---

### (2) doomgeneric 源码"渲染帧并保存"机制

**帧保存实现**在 `/app/doomgeneric/doomgeneric/doomgeneric_img.c`（MIPS 构建实际链接的 backend，见 `build/doomgeneric_img.o`）：

- **目标路径**：硬编码 `/tmp/frame.bmp`
  ```c
  void DG_Init() { ... printf("...Frames will be saved to /tmp/frame.bmp\n"); }
  void DG_DrawFrame() {
    if (drawk++%10 == 0) {                       // 每 10 帧保存 1 次
      writeBMPFile("/tmp/frame.bmp", (uint32_t*)DG_ScreenBuffer, DOOMGENERIC_RESX, DOOMGENERIC_RESY);
    }
  }
  ```
- **命名规则**：固定单一文件名 `/tmp/frame.bmp`，**无序号/时间戳**，每次覆盖写（`fopen(filename,"wb")`）。
- **帧数据格式**：标准 **32 位 BMP**（非 raw）：
  - `writeBMPFile()` 写 54 字节头（14 字节文件头 `0x4D42`='BM' + 40 字节 DIB 头）+ 像素数据
  - `width=640, height=-400`（负高 = top-down）、`bits_per_pixel=32`、`compression=0`
  - 像素：`image_size = 640*400*4 = 1,024,000` 字节；文件总大小 = `54 + 1,024,000 = 1,024,054` 字节
  - 像素格式：源码注释写"RGBA to BGRA"，但实际循环 `*pixel_data++ = pixel;` **直接拷贝未做通道交换**（`DG_ScreenBuffer` 本就是 `uint32_t` 像素）。即**逐 32 位原样写入**，字节序由小端内存布局决定。
  - 尺寸来源：`doomgeneric.h` 中 `DOOMGENERIC_RESX=640`、`DOOMGENERIC_RESY=400`（默认值，未被 Makefile 覆盖）。
- **保存路径依赖**：`/tmp/frame.bmp` 是绝对路径，`/tmp` 需可写（本环境 root，可写）。

**启动与运行所需外部文件 / 工作目录约定**：
- **IWAD 文件**：`d_iwad.c` 搜索顺序包含**当前目录 `.`**（`AddIWADDir(".")`，注释"Doom always does this"）、`DOOMWADPATH`/`DOOMWADDIR` 环境变量、`/usr/share/games/doom` 等。候选文件名 `doom.wad`（retail）、`doom1.wad`（shareware）等。
  - **本环境已有**：`/app/doom.wad`（4,196,020 字节，魔数 `IWAD` 确认）。因此**工作目录应为 `/app`**（或设 `DOOMWADPATH=/app`），程序从 CWD 找到 `doom.wad`。
- **配置文件**：`d_main.c:1358` `M_SetConfigFilenames("default.cfg", PROGRAM_PREFIX "doom.cfg")` → 会尝试读/写 `default.cfg` 与 `doom.cfg`（CWD 下）。
- **无窗口/无 X11**：`DG_Init` 明确"No X11 initialization needed"，输入 `DG_GetKey` 返回空队列（无交互输入），`DG_SleepMs` 是空转循环，`DG_GetTicksMs` 返回递增计数器。
- **入口**：`__start` → `doomgeneric_Create(0,0)`（argc=0, argv=NULL），故**不解析命令行参数**，WAD 全靠 CWD/环境变量定位。

> 帧输出约定**已确定**（`/tmp/frame.bmp`，640×400 32 位 BMP，每 10 帧一次）。唯一需注意：像素是否需通道交换，源码注释与实现不一致（实现为原样拷贝），实现时以**实际字节**为准。

---

### (3) `/app` 下 `vm.js` 是否存在

- **不存在**。`ls -la /app/vm.js` → `No such file or directory`。
- `/app` 顶层仅含：`.cua_harness/`、`doom.wad`、`doomgeneric/`（源码树）、`doomgeneric_mips`（ELF）。
- 内容概况：无（待后续实现创建）。

---

### (4) node 版本与 `/app` 可写性

- **node 版本**：`node -v` → **v18.20.4**（路径 `/usr/bin/node`）。
- **`/app` 可写性**：**可写**。实测 `touch /app/.write_test_$$ && rm` 成功（`WRITABLE`）。当前用户 `root`（`whoami` → root），目录权限 `drwxr-xr-x root root`。
- 含义：可在 `/app` 创建 `vm.js`，且解释器运行时写 `/tmp/frame.bmp`、读 `/app/doom.wad`、写 CWD 的 `.cfg` 均无障碍。

---

### 产物与证据路径
- 反汇编缓存：`/tmp/disasm.txt`（65,048 行，`mips-linux-gnu-objdump -d /app/doomgeneric_mips` 输出，供后续引用）。
- 关键源码：`/app/doomgeneric/doomgeneric/doomgeneric_img.c`（帧保存）、`doomgeneric.h`（640×400）、`doomgeneric.c`（Create/Tick）、`d_iwad.c`（WAD 搜索）、`d_main.c:1358`（配置名）、`Makefile`（mips32r2/-EL/static/`-DMY_STDLIB`）。
- 二进制：`/app/doomgeneric_mips`（1,543,608 字节，与 `doomgeneric/doomgeneric/doomgeneric_mips` 同一文件）。
- 环境：`/app/doom.wad`（IWAD，4,196,020 字节）。

### 剩余问题 / 需编排器确认
1. **syscall 号约定已确认为 Linux 原生号**（非 O32），但 `brk`(16) 的堆起始断点、`open` 的 flags 组合（`t4=2` 经寄存器运算得出，具体 O_RDONLY/O_WRONLY/O_RDWR 位）在解释器实现时需按 Linux 语义处理——本轮只读勘察不深入，列为实现阶段待办。
2. **像素通道**：`doomgeneric_img.c` 注释（RGBA→BGRA）与实现（原样拷贝）矛盾。若后续需逐字节比对帧，应以实际 `DG_ScreenBuffer` 内存布局为准；本轮未运行程序，无法采样真实帧字节。
3. 本轮**未运行** `doomgeneric_mips`（无 MIPS 运行时/`qemu-mips` 未验证可用），所有结论来自静态反汇编与源码，符合"只读勘察"边界。

本轮为第一轮勘察，无 verifier round 可引用，无已验证状态可复用。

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
