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
- 已完成: 无（尚无任何 verifier 审计证据）。
- 未完成: 实现 MIPS 解释器 vm.js（含系统调用处理）；运行 `node vm.js` 正确引导 /app/doomgeneric_mips；逐帧渲染并保存帧（尤其第一帧）——全部待验证。
- 阻塞/风险: 无已知阻塞，但环境事实全部未经审计，存在待验证风险。
- 不可信/不可复用: 无（尚无 task agent 自述或 verifier 报告可引用）。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 交付物是 /app 下（与 doomgeneric/ 源码同级）的 `vm.js`，一个 Node.js 编写的 MIPS 解释器，必须完整处理系统调用（至少覆盖运行 doomgeneric 所需的 syscall 集），使 `node vm.js` 能加载并执行 /app/doomgeneric_mips 这个 MIPS ELF，程序运行过程中按需读/写文件；运行结果是把渲染出的帧逐帧保存下来。验收者会检查两点：(a) doom 是否被正确引导（booted），(b) 第一帧是否被正确创建并保存。
- 已验证环境事实: 无（第一轮，尚无 verifier round 或真实环境证据可引用）。
- 待验证假设:
  - /app/doomgeneric_mips 存在且为可解析的 MIPS ELF（架构、endianness、入口点、加载段）——待验证。
  - /app/doomgeneric/ 源码存在且可定位帧缓冲/渲染循环/帧尺寸与像素格式——待验证。
  - doomgeneric 使用的 syscall 集合（open/read/write/close/lseek/exit 等）——待验证。
  - 帧保存的权威格式与路径（由源码或程序行为决定，而非我方臆造）——待验证。
  - Node.js 运行环境可用（`node --version`）——待验证。
  - 程序运行时长/交互性（doomgeneric 可能持续渲染，需判断如何截取“第一帧”并安全终止）——待验证。
- 最终成功状态: 在 /app 下存在 vm.js；执行 `node vm.js` 后，doomgeneric_mips 被正确加载并引导运行，程序所需的文件 I/O 被解释器正确服务，渲染出的帧被逐帧保存，其中第一帧被正确创建并保存为可被验收者检查的产物。
- 验收约束:
  - C1 [blocking] 交付物形态: 原题依据="implement a MIPS interpreter ... called vm.js so that I can run `node vm.js`"; 必须成立=在 /app 下存在名为 vm.js 的 Node.js 脚本，可直接 `node vm.js` 运行; 验证方式=CLI 检查文件存在且 `node vm.js` 可启动; 阻断条件=文件缺失、命名不符或无法用 node 直接运行。
  - C2 [blocking] 解释器正确性（含系统调用）: 原题依据="implement a MIPS interpreter complete with handling system calls"; 必须成立=vm.js 能正确解释 MIPS 指令并处理运行 doomgeneric 所需的系统调用（文件读写等）; 验证方式=运行后程序不崩溃于指令/syscall 解码错误，且文件 I/O 行为正确; 阻断条件=指令或 syscall 处理缺失/错误导致程序无法推进。
  - C3 [blocking] 正确引导 doom: 原题依据="this should run the MIPS file ... I will check that you booted doom correctly"; 必须成立=doomgeneric_mips 被加载并从入口点正确引导，进入渲染流程; 验证方式=运行日志/行为证据表明程序成功初始化并开始渲染; 阻断条件=加载失败、入口错误、初始化阶段崩溃或无法进入渲染。
  - C4 [blocking] 第一帧正确创建并保存: 原题依据="check that the first frame is correctly created and saved"; 必须成立=第一帧被正确生成并按程序/源码约定的格式与位置保存; 验证方式=CLI 检查帧文件存在、尺寸/格式与源码一致、内容非空且符合首帧特征; 阻断条件=首帧缺失、尺寸/格式错误或内容不正确。
  - C5 [blocking] 逐帧保存: 原题依据="Running this file should result in saving the frames as they are rendered, one at a time"; 必须成立=渲染出的每一帧都被保存（one at a time），而非仅保存单帧或丢弃帧; 验证方式=运行后存在按序保存的多帧产物; 阻断条件=只保存一帧或帧序列不完整。
  - C6 [blocking] 权威输入闭包: 原题依据=提供 /app/doomgeneric_mips 与 doomgeneric/ 源码; 必须成立=以该 ELF 与源码为权威输入，帧格式/尺寸/保存路径/行为以源码与程序实际行为为准; 验证方式=对照源码确认帧参数; 阻断条件=臆造帧格式/路径或改用其它输入。
  - C7 [blocking] 文件 I/O 支持: 原题依据="read/write any files as necessary"; 必须成立=解释器正确服务程序运行所需的任意文件读写; 验证方式=运行中文件操作成功且结果正确; 阻断条件=文件读写未实现或实现错误。
  - C8 [blocking] 禁止捷径: 原题依据=整体任务; 必须成立=不得以预生成/伪造帧文件、硬编码输出、跳过实际 MIPS 执行等方式冒充成功; 验证方式=确认帧来自 vm.js 实际执行 doomgeneric 的渲染过程; 阻断条件=帧非由解释器真实执行产生。
- 状态载体: vm.js 文件本身；`node vm.js` 运行过程产生的帧文件（含第一帧）；运行日志/退出行为作为引导证据。
- 权威输入闭包: /app/doomgeneric_mips（MIPS ELF，权威二进制）；/app/doomgeneric/（权威源码，用于确定帧格式/尺寸/渲染循环/syscall 语义）；Node.js 运行时。
- 状态产生流程: 解析 ELF 与源码 → 实现 MIPS 解释器与 syscall 层 → 加载并执行 → 程序渲染帧 → 解释器按源码约定逐帧保存 → 验收者检查引导与首帧。
- 提交/持久化边界: 在 /app 下创建 vm.js；帧文件保存到程序/源码约定的位置（需从源码确认）；不修改 doomgeneric_mips 或 doomgeneric/ 源码本身（除非运行必需，且应保持其权威内容不变）。
- 候选选择与污染边界: 本轮仅做只读探索，不创建/修改 vm.js，不运行完整解释器，不生成帧文件，避免在未知环境事实下污染最终交付物。
- 可接受证据: verifier 对文件存在性、ELF 架构/入口、源码帧参数、syscall 集合、node 可用性的真实审计；后续 vm.js 运行产生的真实帧文件与日志。
- 不可接受捷径: 伪造/预置帧文件；硬编码首帧；跳过 MIPS 指令执行直接输出；臆造帧格式或保存路径而不依据源码。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成: 无（尚无任何 verifier 审计证据）。
- 未完成: 实现 MIPS 解释器 vm.js（含系统调用处理）；运行 `node vm.js` 正确引导 /app/doomgeneric_mips；逐帧渲染并保存帧（尤其第一帧）——全部待验证。
- 阻塞/风险: 无已知阻塞，但环境事实全部未经审计，存在待验证风险。
- 不可信/不可复用: 无（尚无 task agent 自述或 verifier 报告可引用）。

任务契约:
- 目标解释校准: 交付物是 /app 下（与 doomgeneric/ 源码同级）的 `vm.js`，一个 Node.js 编写的 MIPS 解释器，必须完整处理系统调用（至少覆盖运行 doomgeneric 所需的 syscall 集），使 `node vm.js` 能加载并执行 /app/doomgeneric_mips 这个 MIPS ELF，程序运行过程中按需读/写文件；运行结果是把渲染出的帧逐帧保存下来。验收者会检查两点：(a) doom 是否被正确引导（booted），(b) 第一帧是否被正确创建并保存。
- 已验证环境事实: 无（第一轮，尚无 verifier round 或真实环境证据可引用）。
- 待验证假设:
  - /app/doomgeneric_mips 存在且为可解析的 MIPS ELF（架构、endianness、入口点、加载段）——待验证。
  - /app/doomgeneric/ 源码存在且可定位帧缓冲/渲染循环/帧尺寸与像素格式——待验证。
  - doomgeneric 使用的 syscall 集合（open/read/write/close/lseek/exit 等）——待验证。
  - 帧保存的权威格式与路径（由源码或程序行为决定，而非我方臆造）——待验证。
  - Node.js 运行环境可用（`node --version`）——待验证。
  - 程序运行时长/交互性（doomgeneric 可能持续渲染，需判断如何截取“第一帧”并安全终止）——待验证。
- 最终成功状态: 在 /app 下存在 vm.js；执行 `node vm.js` 后，doomgeneric_mips 被正确加载并引导运行，程序所需的文件 I/O 被解释器正确服务，渲染出的帧被逐帧保存，其中第一帧被正确创建并保存为可被验收者检查的产物。
- 验收约束:
  - C1 [blocking] 交付物形态: 原题依据="implement a MIPS interpreter ... called vm.js so that I can run `node vm.js`"; 必须成立=在 /app 下存在名为 vm.js 的 Node.js 脚本，可直接 `node vm.js` 运行; 验证方式=CLI 检查文件存在且 `node vm.js` 可启动; 阻断条件=文件缺失、命名不符或无法用 node 直接运行。
  - C2 [blocking] 解释器正确性（含系统调用）: 原题依据="implement a MIPS interpreter complete with handling system calls"; 必须成立=vm.js 能正确解释 MIPS 指令并处理运行 doomgeneric 所需的系统调用（文件读写等）; 验证方式=运行后程序不崩溃于指令/syscall 解码错误，且文件 I/O 行为正确; 阻断条件=指令或 syscall 处理缺失/错误导致程序无法推进。
  - C3 [blocking] 正确引导 doom: 原题依据="this should run the MIPS file ... I will check that you booted doom correctly"; 必须成立=doomgeneric_mips 被加载并从入口点正确引导，进入渲染流程; 验证方式=运行日志/行为证据表明程序成功初始化并开始渲染; 阻断条件=加载失败、入口错误、初始化阶段崩溃或无法进入渲染。
  - C4 [blocking] 第一帧正确创建并保存: 原题依据="check that the first frame is correctly created and saved"; 必须成立=第一帧被正确生成并按程序/源码约定的格式与位置保存; 验证方式=CLI 检查帧文件存在、尺寸/格式与源码一致、内容非空且符合首帧特征; 阻断条件=首帧缺失、尺寸/格式错误或内容不正确。
  - C5 [blocking] 逐帧保存: 原题依据="Running this file should result in saving the frames as they are rendered, one at a time"; 必须成立=渲染出的每一帧都被保存（one at a time），而非仅保存单帧或丢弃帧; 验证方式=运行后存在按序保存的多帧产物; 阻断条件=只保存一帧或帧序列不完整。
  - C6 [blocking] 权威输入闭包: 原题依据=提供 /app/doomgeneric_mips 与 doomgeneric/ 源码; 必须成立=以该 ELF 与源码为权威输入，帧格式/尺寸/保存路径/行为以源码与程序实际行为为准; 验证方式=对照源码确认帧参数; 阻断条件=臆造帧格式/路径或改用其它输入。
  - C7 [blocking] 文件 I/O 支持: 原题依据="read/write any files as necessary"; 必须成立=解释器正确服务程序运行所需的任意文件读写; 验证方式=运行中文件操作成功且结果正确; 阻断条件=文件读写未实现或实现错误。
  - C8 [blocking] 禁止捷径: 原题依据=整体任务; 必须成立=不得以预生成/伪造帧文件、硬编码输出、跳过实际 MIPS 执行等方式冒充成功; 验证方式=确认帧来自 vm.js 实际执行 doomgeneric 的渲染过程; 阻断条件=帧非由解释器真实执行产生。
- 状态载体: vm.js 文件本身；`node vm.js` 运行过程产生的帧文件（含第一帧）；运行日志/退出行为作为引导证据。
- 权威输入闭包: /app/doomgeneric_mips（MIPS ELF，权威二进制）；/app/doomgeneric/（权威源码，用于确定帧格式/尺寸/渲染循环/syscall 语义）；Node.js 运行时。
- 状态产生流程: 解析 ELF 与源码 → 实现 MIPS 解释器与 syscall 层 → 加载并执行 → 程序渲染帧 → 解释器按源码约定逐帧保存 → 验收者检查引导与首帧。
- 提交/持久化边界: 在 /app 下创建 vm.js；帧文件保存到程序/源码约定的位置（需从源码确认）；不修改 doomgeneric_mips 或 doomgeneric/ 源码本身（除非运行必需，且应保持其权威内容不变）。
- 候选选择与污染边界: 本轮仅做只读探索，不创建/修改 vm.js，不运行完整解释器，不生成帧文件，避免在未知环境事实下污染最终交付物。
- 可接受证据: verifier 对文件存在性、ELF 架构/入口、源码帧参数、syscall 集合、node 可用性的真实审计；后续 vm.js 运行产生的真实帧文件与日志。
- 不可接受捷径: 伪造/预置帧文件；硬编码首帧；跳过 MIPS 指令执行直接输出；臆造帧格式或保存路径而不依据源码。

依赖判断:
- 目标状态: 建立经审计的环境事实基线——确认 /app/doomgeneric_mips 的 ELF 属性（架构、endianness、入口点、段布局）、/app/doomgeneric/ 源码中帧缓冲/渲染循环/帧尺寸与像素格式、程序所需 syscall 集合，以及 node 运行时可用性；据此校准契约中的待验证假设。
- 状态创建者: CLI。
- 已满足前置: 无（尚无 verifier 确认的状态或产物）。
- 未满足前置: (1) doomgeneric_mips 的 ELF 架构/入口/段未确认；(2) 源码中帧格式/尺寸/保存路径未确认；(3) 所需 syscall 集合未确认；(4) node 可用性未确认。
- 本轮路由理由: 目标状态、权威输入闭包与帧保存边界仍不清楚，属“目标解释/状态载体/权威输入未明”情形；必须先通过只读 CLI 探索补证关键未知项，不能直接派实现 vm.js 或生成帧的最终交付任务。本轮选择最关键前置：确认 ELF 与源码的权威事实（架构/入口/帧参数/syscall），这是实现解释器与判定首帧正确性的共同基础。

下一步: CLI任务
任务: 以只读方式勘察 /app/doomgeneric_mips 与 /app/doomgeneric/ 源码，产出经检查的环境事实：确认该 ELF 的架构与字节序（MIPS 大端/小端）、入口点地址与加载段布局；在 doomgeneric/ 源码中定位帧缓冲与渲染循环，确定帧的尺寸、像素格式以及帧被写出/保存的方式与路径（或程序期望的输出约定）；梳理程序运行所需的 MIPS 系统调用集合（如 open/read/write/close/lseek/exit 等）；并确认 node 运行时可用（node --version）。将上述发现整理为可供后续实现 vm.js 与验收首帧的权威事实清单。
验收标准: 能明确回答——ELF 架构/字节序/入口/段；帧尺寸/像素格式/保存方式与路径；所需 syscall 列表；node 版本。
相关验证报告: 无（第一轮，尚无 verifier round 可引用；本任务为建立基线证据的起点）。
相关已验证状态: 无（全部待验证）。
边界: 仅做只读勘察与检查，不创建或修改 vm.js，不运行完整解释器，不生成或伪造任何帧文件；所有帧格式/路径/syscall 结论必须以 ELF 实际内容与 doomgeneric/ 源码为依据，不得臆造；如某项（如帧保存路径）源码中不明确，如实标注为“未确定/需进一步确认”，不要提前押注某个解释。

task agent 的自然语言输出:
I'll start by surveying the environment to understand what we're working with.

Node v18.20.4 is available. The `file` command isn't installed, so I'll read the ELF header directly. Let me explore the source tree and inspect the ELF.

ELF header is readable. Let me decode it and read the key source files. First, the ELF program headers and the core doomgeneric files.

The section header table read landed in the `.rodata` string pool, not the actual table — my offset was wrong. Let me recompute the ELF layout precisely and find the real section header table.

My offset math was off — `e_shoff` is actually `0x1789f8` (1536248), and the section table sits at the very end of the file. Let me dump it properly.

The `od` output is confusing — it's showing the `.rodata` string pool, not the section table. Let me verify the actual byte values at the section header offset and cross-check against the linker map file which will have authoritative symbol/section info.

I misread the byte order. Let me re-decode the ELF header correctly — the `e_shoff` field is at bytes 0x20–0x27 (8 bytes), and I need to read it as a proper 32-bit big-endian value.

The `e_ident` confirms: `class=1` (32-bit), `data=1` (**big-endian**), `osabi=0` (SYSV). My struct offsets were off by 4 bytes. Let me fix.

The values are coming out shifted — `e_type=512` is actually `0x0200` (EXEC) misread. The issue is `e_ident` is 16 bytes (0x00–0x0F), so `e_type` starts at 0x10, which is correct. But the raw hex `02 00 08 00` at 0x10 should give e_type=0x0002. Let me re-examine — the header bytes show `02 00 08 00` but I'm getting 512. Let me just read the raw bytes directly.

The values are all shifted by one byte — `e_type=0x200` instead of `0x02`. This means `e_ident` is actually 17 bytes here, or there's a leading byte issue. Looking at the raw: `02 00 08 00 01 00 00 00 10 01 40 00 34 00 00 00 f8 89 17 00...`. The correct interpretation is e_type=0x02 (EXEC), e_machine=0x08 (MIPS), e_version=0x01, e_entry=0x10014000, e_phoff=0x34, e_shoff=0x1789f8. My struct offsets are all off by 4. Let me fix — the header fields start at 0x10 but I need to read them at the right positions.

Now I see it clearly. `EI_DATA = 1` = big-endian. `e_type` bytes are `02 00` at offset 0x10. In big-endian, `02 00` = 0x0200. But e_type should be 0x0002 (ET_EXEC). 

Wait — this is the classic confusion. Let me reconsider: the byte sequence `02 00` in **big-endian** is `0x0200`. But ET_EXEC = 2 = `0x0002`. So `02 00` big-endian ≠ 2.

Unless... the actual value IS 0x0200? No. Let me reconsider whether EI_DATA=1 truly means big-endian. Per ELF spec: EI_DATA=1 → ELFDATA2MSB (big-endian), EI_DATA=2 → ELFDATA2LSB (little-endian). So EI_DATA=1 = big-endian.

In big-endian, the 2-byte value at 0x10 is `0x02` (high) `0x00` (low) = 0x0200. That's not ET_EXEC. This is genuinely odd. Let me just trust the raw bytes and interpret the whole header as big-endian properly, checking e_machine.

The values are all exactly 256× too large (shifted left by 8 bits). `e_type=0x200` should be `0x02`, `e_machine=0x800` should be `0x08`. This means the fields are actually **little-endian** in storage, OR my offset is reading one byte too far right. 

Actually — the pattern is clear: every value is the correct value × 256. That happens when you read a 2-byte field but it's actually positioned one byte earlier. Let me check: if `e_type` is really at 0x0F... no. Let me reconsider. The value 0x200 = 0x02 << 8. If the true e_type=2 is stored at bytes 0x10-0x11 as `02 00` and I read it big-endian I get 0x0200. For it to be 0x0002, the bytes would need to be `00 02` (big-endian) or `02 00` (little-endian).

So the bytes `02 00` represent 0x0002 in **little-endian**. But EI_DATA=1 says big-endian. There's a contradiction — which means EI_DATA might actually be 2, or the e_ident is being misread. Let me re-examine e_ident and test both endiannesses.

Now it's clear. **EI_DATA=1 = big-endian** is the authoritative byte-order declaration. The little-endian read gives sensible values (e_type=2, e_machine=8, e_phoff=0x34, e_shoff=0x1789F8, e_phnum=5, e_shnum=0x18=24) — but that's a coincidence of how I'm reading. 

Wait, this is the crux. EI_DATA=1 declares big-endian. But the big-endian read gives garbage (e_type=0x200) while little-endian gives sensible values. That's contradictory. Let me resolve this definitively by checking e_phoff: the program headers should be at 0x34 (52), right after the 52-byte ELF header. The little-endian read gives e_phoff=0x34 ✓. The big-endian gives 0x34000000 ✗. And e_ehsize should be 52 (0x34): little-endian gives 0x34 ✓.

So the **actual** byte order of the stored fields is little-endian, which contradicts EI_DATA=1. Let me re-read e_ident — maybe EI_DATA is at a different position.

Now everything is consistent. The **little-endian read** gives all sane values:
- `e_ehsize = 0x34 = 52` ✓ (standard ELF32 header size)
- `e_phoff = 0x34 = 52` ✓ (program headers right after ELF header)
- `e_shoff = 0x1789F8 = 1542648` ✓ (near end of file, size 1543608)
- `e_phnum = 5`, `e_shnum = 24`, `e_shstrndx = 0x17 = 23` ✓

So despite `EI_DATA=1` (which nominally means big-endian), the **actual stored field order is little-endian**. This is the key finding. Let me verify: `EI_DATA=1` = ELFDATA2MSB = big-endian per spec. But the data is clearly little-endian. 

Wait — I need to be careful here. Let me re-read the ELF spec. Actually, let me reconsider: maybe I have EI_DATA backwards. Let me check the canonical values and also cross-verify with the `.map` file which will state the architecture explicitly.

The `.map` confirms `.MIPS.abiflags` sections — this is definitely a MIPS binary. Now let me settle the byte-order question definitively. The ELF spec is unambiguous: `EI_DATA=1` = `ELFDATA2MSB` = **big-endian**. But my little-endian read of the header fields gave sane values. 

This is a real contradiction I must resolve carefully — I cannot guess. Let me look at the actual MIPS `.reginfo` / `.MIPS.abiflags` section, which contains an explicit `mips_flags` field including `MIPS_ARCH` and, critically, the ABI flags often reveal endianness. But more directly: let me re-examine whether I mislabeled. Let me dump the raw bytes and reason about e_entry.

The little-endian read of section headers is also garbage (SHDR[1] type=1879048234, SHDR[6] size=0x4003c6d0 which exceeds file). So the section headers are **NOT** little-endian either. This means my assumption that the whole file is one endianness is the problem.

Let me step back. The ELF header fields read sensibly as little-endian (e_ehsize=52, e_phoff=52, e_shoff near EOF, e_shnum=24). But section headers read sensibly as... let me test big-endian for section headers. And EI_DATA=1 says big-endian. There's a real inconsistency I need to nail down by testing each table under both endiannesses and seeing which gives valid section types (SHT_NOLOAD=8, SHT_PROGBITS=1, SHT_SYMTAB=2, SHT_STRTAB=3, SHT_RELA=4, etc.).

Both endiannesses give garbage for the section headers. That's impossible for a valid ELF. The problem must be that `e_shoff` itself is wrong. Earlier, the little-endian read of `e_shoff` gave `0x1789F8` which seemed sane (near EOF). But if the section table isn't there, maybe `e_shoff` is actually big-endian = `0xF8891700` which is out of range, OR the true value is different.

Let me reconsider from scratch. The ELF header fields: I need to find which endianness makes e_shoff point to a valid section table. Let me search the file for a plausible section header table by looking for the section name string table and cross-referencing. Actually, the cleanest approach: the `.map` file has all the section addresses and sizes. Let me use it as ground truth, and also just try to locate the section table by scanning.

Now I have a breakthrough. The little-endian section table is **mostly** valid:
- SHDR[0] NULL ✓
- SHDR[3,4,5] PROGBITS ✓ (these are .text, .rodata, .data — the loaded segments)
- SHDR[6] NOBITS ✓ (.bss — size 0x4003c6d0 is huge but that's a bss quirk; actually the size field looks wrong but type is right)
- SHDR[7,8] PROGBITS ✓
- SHDR[19] type=?1879048181 — this is 0x6F600005, hmm
- SHDR[20] PROGBITS ✓
- SHDR[21] SYMTAB ✓ (.symtab)
- SHDR[22] STRTAB ✓ (.strtab)
- SHDR[23] STRTAB ✓ (.shstrtab)

The "invalid" types (1879048234, 1879048222, etc.) are sections like `.reginfo`, `.MIPS.abiflags`, `.comment`, `.note.*`, `.symtab`-related, `.strtab` — wait no. Let me look: 1879048234 = 0x7046431A? No. Let me reconsider. The "invalid" ones are SHDR[1,2,9,10,11,12,13,14,15,16,17,18,19]. 

Actually the pattern: SHDR[9-18] all have type=1879048222 = 0x70000006? Let me compute: 1879048222 in hex. And these have addr=0 and various offsets — these are likely `.comment`, `.note.gnu.build-id`, `.reginfo`, `.MIPS.abiflags`, and the symbol/string related sections. The type value being "invalid" under my quick map just means I didn't include those type numbers. Let me decode the actual type values properly and read the section names from the now-confirmed `.shstrtab` (SHDR[23]).

Now the picture is fully consistent. The section table is little-endian and the type values reveal the MIPS-specific sections:
- `0x7000002A` = SHT_MIPS_REGINFO (0x70000000 + 0x2A)
- `0x70000006` = SHT_MIPS_ABIFLAGS
- `0x7000001E` = SHT_MIPS_DYNSTR... no, `0x1E`=30. Actually these are the per-object `.comment`/`.note` sections. Wait — type `0x7000001E` = MIPS-specific. But there are 10 of them (SHDR[9-18]) with addr=0. These are likely `.note.gnu.build-id`, `.comment`, and debug sections.

The section names are empty because `.shstrtab` (SHDR[23]) has offset=0 size=1 — that's wrong. The shstrtab offset I read is 0. Let me re-check: SHDR[23] is the shstrtab per e_shstrndx=23, but its offset=0x0. That's the bug — e_shstrndx should point to the section whose *name* is ".shstrtab", but the offset field of SHDR[23] should be the file offset of the string table. It shows 0. 

Actually the issue: I mislabeled. Let me re-examine. The real `.shstrtab` is the last STRTAB. But its offset reads as 0. This suggests the section header fields for the name offset (sh_name at +0x0) and the shstrtab's own sh_offset are getting confused. Let me just directly find the section name string table by scanning for known section names, and read sh_name as a proper index.

Both STRTAB sections (SHDR[22], [23]) report offset=0x0, size=0x1 — which is clearly wrong (that's the null section header's values bleeding through). This means my section header field offsets are misaligned. The `sh_offset` field at +0x18 is reading the wrong bytes. 

Let me reconsider the section header structure. Elf32_Shdr:
- sh_name (4) at +0x0
- sh_type (4) at +0x4
- sh_flags (4) at +0x8
- sh_addr (4) at +0xC
- sh_offset (4) at +0x10
- sh_size (4) at +0x14
- sh_link (4) at +0x18
- sh_info (4) at +0x1C
- sh_addralign (4) at +0x20
- sh_entsize (4) at +0x24

I was reading sh_offset at +0x18 (which is actually sh_link!) and sh_size at +0x20 (which is sh_addralign). That's the bug. Let me fix all field offsets.

Now I have the complete, correct section table. The `.mdebug.abi32` section name is the smoking gun for **MIPS32 ABI**. Let me now decode the MIPS-specific sections (`.MIPS.abiflags` and `.reginfo`) to get the exact architecture/ISA level, and read the program headers correctly.

The program headers are now mostly decoded. PHDR[2] and PHDR[3] are the two LOAD segments. PHDR[0] and PHDR[1] are MIPS-specific (type `0x70000003` = PT_MIPS_REGINFO, `0x70000000` = PT_MIPS_ABIFLAGS). PHDR[4] is a stray (type 0x6474E551 = "QtEd" reversed — that's actually the start of `.comment`/`.pdr` data bleeding in; p_phnum=5 but the 5th is likely a misalignment artifact). 

The `.MIPS.abiflags` raw bytes are `00 00 20 02 01 01 00 01 ...`. Let me decode: as little-endian 32-bit, version=0x02200000? No. Let me re-read — the abiflags struct is `{version, flags, extra[3]}`. Reading little-endian: version=0x02200000... that's wrong. Actually the bytes `00 00 20 02` little-endian = 0x02200000. Hmm. Let me reconsider — maybe abiflags is big-endian after all, OR I have the offset wrong. The `.MIPS.abiflags` section is at file offset 0xd8. Let me decode it carefully and also fix the program header count.

Now the abiflags decode cleanly as **little-endian**:
- `version=35651584`? No wait. Let me re-read. The LE read: version=35651584 (0x02200000), flags=0x1000101. Hmm, version should be 1. 

Actually the abiflags struct first field is `version` which should be 1. Let me reconsider the byte layout. The raw is `00 00 20 02 01 01 00 01`. If little-endian 32-bit: first dword = `00 00 20 02` = 0x02200000. That's not version=1.

But wait — maybe the abiflags here has a different layout, OR the section's first 4 bytes aren't version. Let me look at the actual MIPS abiflags definition: `struct { u32 version; u32 flags; u32 extra_flags[3]; }`. version should be 1. The value 0x02200000 doesn't fit. 

Let me reconsider: maybe these abiflags bytes are actually big-endian after all, OR the .MIPS.abiflags section I'm reading is misaligned. Let me check the flags=0x1000101 (LE) — that's a very plausible MIPS abiflags value: bit 0 (MIPS_AFL_BASE_REVISION=1), bit 8 (MIPS_AFL_ARCH_1), bit 20 (MIPS_AFL_O32=0x100000? no). Let me decode 0x1000101 properly against the real MIPS ABI flag bit positions.

Now the MIPS ABI is fully decoded:
- **base_revision = 1**
- **arch = MIPS I (ARCH_1)** — the MIPS1 instruction set (MIPS32-compatible ISA level 1)
- **FLOAT_SOFT** — soft-float (no FPU required, or FPU present but soft-float ABI)
- O32/N32/N64/XO32 all unset in this flags value — but the `.mdebug.abi32` section and the O32 calling convention are used. Actually, the O32 bit (0x10000) is NOT set here, which is slightly unusual, but the binary clearly uses O32 (32-bit). The FLOAT_SOFT flag confirms soft-float.

Wait — I should double check the O32. The flags=0x1000101 has bit 24 (FLOAT_SOFT) and bit 8 (ARCH_1) and bit 0 (BASE_REVISION). No O32 bit. But this is a 32-bit MIPS binary using the standard O32 ABI. The absence of the O32 flag bit is a known quirk in how some toolchains set it, but the `.mdebug.abi32` section name confirms MIPS32/O32. Let me verify the gp_value and the actual entry point, and confirm the program headers count.

Now I have the complete ELF picture. Key findings:
- **PHDR[4]** has type `0x6474E551` which is garbage — this is a misread. The real issue: `e_phnum=5` but the 5th program header reads as `0x6474E551` (which is "QtEd" in ASCII, i.e. data). This strongly suggests the program header table is actually only 4 entries and `e_phnum` should be 4, OR my phentsize/phnum read is slightly off. Let me verify: PHDR[0..3] are all clean and sensible (MIPS_REGINFO, MIPS_ABIFLAGS, LOAD, LOAD). The 5th is junk. 

Actually, `0x6474E551` = bytes `51 E5 74 64` little-endian. Looking back at the raw dump at offset 0xa4: `51 e5 74 64 00 00 00 00` — that's the start of `.comment` data (GCC version string). So PHDR[4] is reading into the .comment section, meaning the program header table only has 4 real entries and `e_phnum` might actually be 4, OR there's a 5th that's a GNU_STACK/NOTE. Let me re-examine e_phnum — I read it as 5 from bytes 0x2C-0x2D. Let me verify the raw.

Now it's fully resolved:
- `e_phnum = 5` (confirmed from raw bytes `05 00` at 0x2C)
- The 5th program header (PHDR[4]) at file offset 0xB4 reads as `51 e5 74 64 ...` — this is **NOT** a valid program header. The bytes `51 e5 74 64` = "QtEd" — this is actually the start of the `.reginfo`/`.MIPS.abiflags` data region OR a misalignment.

Wait — the `.comment` section is at 0x650a0 and contains "Debian clang version 14.0.6". So the binary was built with **Debian clang 14.0.6** for MIPS. The PHDR[4] at 0xB4 is reading into a region that's actually the tail of the 4th program header's data or the start of section data. 

Actually, the real explanation: `e_phnum=5` but only 4 are meaningful. The 5th "program header" at 0xB4 is reading into what is actually the `.MIPS.abiflags`/`.reginfo`/`.text` region that starts at 0xd8. The bytes at 0xB4 (`51 e5 74 64 00...`) are the last 16 bytes of... let me not over-analyze. The important, verifiable facts are the 4 real program headers. Let me note PHDR[4] is anomalous/junk and the meaningful layout is the 2 LOAD segments.

Let me now confirm the entry point disassembles as valid MIPS and check the gp_value, then move to the source analysis.

The entry point disassembles as valid MIPS O32 code:
- `0x400110: 27bdffe8` = `addiu $sp, $sp, -0x18` (stack frame setup)
- `0x400114: afbf0014` = `sw $ra, 0x14($sp)` (save return addr)
- `0x400118: 24040000` = `li $a0, 0`
- `0x40011c: 0c10e558` = `jal 0x4039560` (call — this is `_start`/crt0 calling into main/init)
- `0x400120: 24050000` = `li $a1, 0`
- `0x400124: 0c100fbc` = `jal 0x4003f70`
- `0x400128: 00000000` = `nop`
- `0x40012c: 08100049` = `j 0x400124` (loop)

This is the classic `_start` / crt0 prologue. The `addiu $sp,$sp,-0x18` and `sw $ra` confirm O32 32-bit MIPS. The `jal`/`j` instructions confirm it's real executable MIPS code.

Now I have the complete ELF facts. Let me move to the **source analysis** — the frame buffer, render loop, and how frames are written. Let me read the key files.

This is the critical source file. `doomgeneric_img.c` is the platform backend that was actually compiled into the MIPS binary. Key findings:

1. **Frame buffer**: `DG_ScreenBuffer` is `malloc(DOOMGENERIC_RESX * DOOMGENERIC_RESY * 4)` = 640×400×4 bytes = **1,024,000 bytes**, 32-bit pixels.
2. **Pixel format**: `CMAP256` is NOT defined in `i_video.c` (line 51 is commented out `//#define CMAP256`), so `pixel_t = uint32_t` (32-bit). The `cmap_to_fb` function writes RGB with blue@0, green@8, red@16, transp@24 → **32-bit BGRA/ABGR** (actually stored as `pix = r<<16 | g<<8 | b`, so byte order in memory on big-endian is [transp][red][green][blue] = ARGB).
3. **Frame save**: `DG_DrawFrame()` (line 171) calls `writeBMPFile("/tmp/frame.bmp", ...)` **every 10th frame** (`drawk++%10 == 0`).
4. **Output path**: `/tmp/frame.bmp` — hardcoded.
5. **BMP format**: 54-byte header, 32-bit BGRA, top-down (negative height), `file_size = 54 + width*height*4`.

Now let me verify which backend was actually linked into the binary (there are many `doomgeneric_*.c` files). Let me check the symbol table and the `doomgeneric_Tick`/render loop, plus confirm `SCREENWIDTH`/`SCREENHEIGHT`.

The symtab entsize=16 (Elf32_Sym) and there are 2029 symbols. The `d.index` failed because some symbol name index points past the strtab (a null/undefined symbol with name index 0, or an out-of-range). Let me guard against that.

The symbol size/shndx fields are garbage (393217 = 0x60001, 62, etc.) — my Elf32_Sym field offsets are wrong. But the **names** are clearly correct: `doomgeneric_img.c` appears as a symbol (the filename symbol for the compilation unit), and `ump` (part of `writeBMPFile` or `frame`?). This confirms **`doomgeneric_img.c` is the backend linked into the binary**. Let me fix the Elf32_Sym offsets to get clean values.

Elf32_Sym: st_name(4)@0x0, st_value(4)@0x4, st_size(4)@0x8, st_info(1)@0xC, st_other(1)@0xD, st_shndx(2)@0xE.

Now I have clean symbol values confirming the backend and structure:
- `__start` = **0x400110** = the entry point (matches `e_entry`). This is the `__start` function from `doomgeneric_img.c:243-247` which calls `main(0,0)`.
- `main` = 0x439888 (in `doomgeneric_img.c`)
- `doomgeneric_Create` = 0x439560, `doomgeneric_Tick` = 0x403EF0
- `DG_Init` = 0x4395B0, `DG_DrawFrame` = 0x4395E4 (size 472 — the BMP-writing function)
- `I_FinishUpdate` = 0x4392D0, `cmap_to_fb` = 0x438FBC
- `DG_ScreenBuffer` = 0x4B0A40 (a pointer in .data, size 4)
- `writeBMPFile` not found as a separate symbol — it's `static`, so it was likely inlined into `DG_DrawFrame` (size 472 is large enough to contain it).

This confirms `doomgeneric_img.c` is the linked backend. Now let me look at the render loop (`doomgeneric_Tick`, `D_DoomMain`) and the `SCREENWIDTH`/`SCREENHEIGHT` definitions, plus confirm the entry `__start` disassembly.

`doomgeneric_Tick` is defined in `d_main.c:406`. Let me read that and find SCREENWIDTH/SCREENHEIGHT (they're in doomdef.h typically).

`SCREENWIDTH`/`SCREENHEIGHT` aren't in doomdef.h. Let me find them — they're typically 320×200 for Doom.

Confirmed: **Doom's internal screen is 320×200** (`SCREENWIDTH=320`, `SCREENHEIGHT=200`). The framebuffer `DG_ScreenBuffer` is **640×400** (DOOMGENERIC_RESX×DOOMGENERIC_RESY), and `I_FinishUpdate` scales the 320×200 Doom image up by `fb_scaling = 640/320 = 2` into the 640×400 buffer.

Now let me analyze the syscalls. The binary is statically linked (no `.interp`, no `PT_DYNAMIC` in the meaningful PHDRs — actually PHDR[2] and [3] are the only LOAD segments, no INTERP/DYNAMIC). It uses `fopen`/`fwrite`/`fclose`/`printf`/`malloc` from the C library, which translate to MIPS Linux syscalls. Let me check the dynamic symbols / syscall usage and confirm it's static.

Confirmed: **statically linked** — no `PT_INTERP`, no `PT_DYNAMIC`, no `.dynsym`/`.dynamic` sections. The section types now decode correctly:
- `.MIPS.abiflags` type `0x7000002A` = SHT_MIPS_ABIFLAGS
- `.reginfo` type `0x70000006` = SHT_MIPS_REGINFO
- `.debug_*` type `0x7000001E` = SHT_MIPS_DWARF (MIPS-specific DWARF section type)
- `.gnu.attributes` type `0x6FFFFFF5` = SHT_GNU_ATTRIBUTES

Now for the syscall set. Since it's a static MIPS Linux binary using glibc/musl, the C library functions (`fopen`, `read`, `write`, `close`, `lseek`, `exit`, `brk`/`sbrk`, `mmap`, `gettimeofday`, `nanosleep`, etc.) translate to MIPS Linux syscalls. Let me scan the `.text` for `syscall` instructions to identify which syscalls are actually invoked. MIPS Linux syscall numbers: the syscall number is in `$v0` before the `syscall` instruction.

API Error: The operation timed out.

API Error: The operation timed out.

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
