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
- 已完成: 无（尚无 verifier 审计证据）。
- 未完成:
  - 环境勘察待验证: `/app/doomgeneric_mips`（MIPS ELF 文件）与 `/app/doomgeneric/`（对应源码）是否真实存在、架构/字节序/入口/依赖库/文件 I/O 行为，待验证。
  - 交付物待创建: `/app/vm.js`（MIPS 解释器 + 系统调用处理，`node vm.js` 可运行）尚未存在，待验证。
  - 运行结果待验证: 运行后能否正确启动 doom、逐帧渲染并将帧保存为文件，待验证。
  - 首帧正确性待验证: 第一帧是否正确生成并保存，待验证。
- 阻塞/风险: 无已知阻塞；但 MIPS 解释器（含系统调用、内存映射、帧渲染与文件写入）实现复杂，属高风险长任务，需逐轮推进。
- 不可信/不可复用: 无（task agent 尚无自述，全部以 verifier 为准）。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 用户要求在 `/app` 下交付一个名为 `vm.js` 的 MIPS 解释器（JavaScript，Node 运行），它必须能加载并执行 `/app/doomgeneric_mips` 这个 MIPS ELF，处理其系统调用（至少覆盖运行 doom 所需的文件读写、内存分配、退出等），在运行过程中把 doom 逐帧渲染出的画面“一帧一帧”保存为文件。用户将验收两点：(a) doom 被正确启动；(b) 第一帧被正确创建并保存。解释器需自行完成 ELF 加载（段映射、入口跳转、MIPS 指令译码执行），不得依赖外部 MIPS 仿真器。
- 已验证环境事实: 无（第一轮，尚无 verifier 证据；以下全部为待验证假设）。
- 待验证假设:
  - `/app/doomgeneric_mips` 存在且为可被解释执行的 MIPS ELF（小端、32 位），待验证。
  - `/app/doomgeneric/` 存在且为对应源码，可用于理解 doom 的渲染/输出/文件 I/O 约定，待验证。
  - Node.js 可用且 `node vm.js` 可在 `/app` 下运行，待验证。
  - doom 通过哪些系统调用/内存区域输出帧数据、帧尺寸/格式/保存路径约定，待验证。
- 最终成功状态: 在 `/app` 下存在 `vm.js`；执行 `node vm.js` 能加载并运行 `/app/doomgeneric_mips`，正确启动 doom，并在运行过程中将渲染出的帧逐帧保存为文件；其中第一帧被正确创建并保存，可供用户检查。
- 验收约束:
  - C1 [blocking] 交付物存在且命名精确: 原题依据="implement ... called vm.js"; 必须成立=在 `/app` 下存在文件 `vm.js`（精确文件名，非其它名称/目录）; 验证方式=CLI 检查 `/app/vm.js` 存在且为可被 node 执行的 JS; 阻断条件=文件不存在、命名不符或不在 `/app`。
  - C2 [blocking] 可运行入口: 原题依据="run `node vm.js`"; 必须成立=在 `/app` 下执行 `node vm.js` 能启动解释器并加载 MIPS 文件（不因缺依赖/语法错误立即崩溃）; 验证方式=CLI 运行 `node vm.js` 观察其进入 MIPS 执行流程; 阻断条件=运行即报错退出、无法加载 ELF。
  - C3 [blocking] 正确启动 doom: 原题依据="check that you booted doom correctly"; 必须成立=解释器正确完成 ELF 段映射、入口跳转并执行 MIPS 指令，使 doom 进入可渲染状态（而非卡死/乱跳/崩溃）; 验证方式=运行日志/系统调用序列显示 doom 初始化并进入渲染循环; 阻断条件=未进入渲染、异常退出或指令译码错误。
  - C4 [blocking] 系统调用处理: 原题依据="complete with handling system calls ... read/write any files as necessary"; 必须成立=解释器实现运行 doom 所需的 MIPS 系统调用（至少文件 open/read/write/close、内存分配、退出等），使 doom 能按需读写文件; 验证方式=观察系统调用被正确响应、文件 I/O 生效; 阻断条件=系统调用缺失/错误导致 doom 无法运行或无法写帧。
  - C5 [blocking] 逐帧保存: 原题依据="saving the frames as they are rendered, one at a time"; 必须成立=在 doom 渲染每帧时，解释器将该帧保存为一个独立文件（一帧一文件，随渲染顺序产生）; 验证方式=运行后在输出目录出现按序递增的多个帧文件; 阻断条件=未保存帧、多帧混入一文件、或仅保存最后一帧。
  - C6 [blocking] 第一帧正确: 原题依据="check that the first frame is correctly created and saved"; 必须成立=第一帧被正确创建（内容对应 doom 实际渲染画面，尺寸/格式正确）并保存为文件; 验证方式=检查第一个帧文件存在、非空、格式/尺寸与 doom 输出一致、内容非全零/非垃圾; 阻断条件=首帧缺失、为空、尺寸/格式错误或内容不正确。
  - C7 [blocking] 权威输入: 原题依据="run the MIPS file"（指 `/app/doomgeneric_mips`）; 必须成立=解释器加载的目标是 `/app/doomgeneric_mips` 本身，而非其它二进制或重编译产物; 验证方式=确认解释器读取的 ELF 路径为该文件; 阻断条件=加载了其它文件或自行重新编译替代。
  - C8 [blocking] 禁止捷径/自包含: 原题依据="implement a MIPS interpreter"; 必须成立=解释器为自包含 JS 实现，不依赖外部 MIPS 仿真器（如 qemu）或预渲染的帧数据; 验证方式=检查 `vm.js` 代码为自行译码执行 MIPS 指令; 阻断条件=调用外部仿真器、硬编码/复制帧文件、跳过实际执行直接写帧。
- 状态载体: `/app/vm.js`（解释器源码）；运行产物为按序保存的帧文件（具体路径/命名/格式待勘察确定）；权威输入为 `/app/doomgeneric_mips` 与 `/app/doomgeneric/` 源码。
- 权威输入闭包: `/app/doomgeneric_mips`（MIPS ELF，解释执行对象）；`/app/doomgeneric/`（源码，用于理解渲染/输出/系统调用约定）；Node.js 运行时。帧的保存路径/格式/尺寸以 doom 源码与 ELF 实际输出约定为准，需勘察确认。
- 状态产生流程: 勘察环境与输入 → 理解 ELF 布局与 doom 渲染/文件 I/O 约定 → 实现 ELF 加载（段映射/入口）→ 实现 MIPS 指令译码执行 → 实现系统调用（文件读写/内存/退出）→ 在渲染点捕获帧并逐帧落盘 → 运行 `node vm.js` 验证启动与首帧。
- 提交/持久化边界: 交付物持久化为 `/app/vm.js` 文件与运行产生的帧文件；不要求修改 `/app/doomgeneric_mips` 或 `/app/doomgeneric/` 源码（除非确有必要且保持其语义）；帧文件需真实由运行产生，非手工伪造。
- 可接受证据: verifier 通过 CLI 确认的文件存在性、`file`/ELF 头解析结果、Node 运行日志、系统调用序列、输出目录中按序帧文件及其首帧内容/尺寸/格式检查。
- 不可接受捷径: 调用 qemu 等外部 MIPS 仿真器；硬编码或复制预渲染帧；跳过实际 MIPS 执行直接写帧文件；加载非 `/app/doomgeneric_mips` 的替代二进制；伪造首帧内容。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成: 无（尚无 verifier 审计证据）。
- 未完成:
  - 环境勘察待验证: `/app/doomgeneric_mips`（MIPS ELF 文件）与 `/app/doomgeneric/`（对应源码）是否真实存在、架构/字节序/入口/依赖库/文件 I/O 行为，待验证。
  - 交付物待创建: `/app/vm.js`（MIPS 解释器 + 系统调用处理，`node vm.js` 可运行）尚未存在，待验证。
  - 运行结果待验证: 运行后能否正确启动 doom、逐帧渲染并将帧保存为文件，待验证。
  - 首帧正确性待验证: 第一帧是否正确生成并保存，待验证。
- 阻塞/风险: 无已知阻塞；但 MIPS 解释器（含系统调用、内存映射、帧渲染与文件写入）实现复杂，属高风险长任务，需逐轮推进。
- 不可信/不可复用: 无（task agent 尚无自述，全部以 verifier 为准）。

任务契约:
- 目标解释校准: 用户要求在 `/app` 下交付一个名为 `vm.js` 的 MIPS 解释器（JavaScript，Node 运行），它必须能加载并执行 `/app/doomgeneric_mips` 这个 MIPS ELF，处理其系统调用（至少覆盖运行 doom 所需的文件读写、内存分配、退出等），在运行过程中把 doom 逐帧渲染出的画面“一帧一帧”保存为文件。用户将验收两点：(a) doom 被正确启动；(b) 第一帧被正确创建并保存。解释器需自行完成 ELF 加载（段映射、入口跳转、MIPS 指令译码执行），不得依赖外部 MIPS 仿真器。
- 已验证环境事实: 无（第一轮，尚无 verifier 证据；以下全部为待验证假设）。
- 待验证假设:
  - `/app/doomgeneric_mips` 存在且为可被解释执行的 MIPS ELF（小端、32 位），待验证。
  - `/app/doomgeneric/` 存在且为对应源码，可用于理解 doom 的渲染/输出/文件 I/O 约定，待验证。
  - Node.js 可用且 `node vm.js` 可在 `/app` 下运行，待验证。
  - doom 通过哪些系统调用/内存区域输出帧数据、帧尺寸/格式/保存路径约定，待验证。
- 最终成功状态: 在 `/app` 下存在 `vm.js`；执行 `node vm.js` 能加载并运行 `/app/doomgeneric_mips`，正确启动 doom，并在运行过程中将渲染出的帧逐帧保存为文件；其中第一帧被正确创建并保存，可供用户检查。
- 验收约束:
  - C1 [blocking] 交付物存在且命名精确: 原题依据="implement ... called vm.js"; 必须成立=在 `/app` 下存在文件 `vm.js`（精确文件名，非其它名称/目录）; 验证方式=CLI 检查 `/app/vm.js` 存在且为可被 node 执行的 JS; 阻断条件=文件不存在、命名不符或不在 `/app`。
  - C2 [blocking] 可运行入口: 原题依据="run `node vm.js`"; 必须成立=在 `/app` 下执行 `node vm.js` 能启动解释器并加载 MIPS 文件（不因缺依赖/语法错误立即崩溃）; 验证方式=CLI 运行 `node vm.js` 观察其进入 MIPS 执行流程; 阻断条件=运行即报错退出、无法加载 ELF。
  - C3 [blocking] 正确启动 doom: 原题依据="check that you booted doom correctly"; 必须成立=解释器正确完成 ELF 段映射、入口跳转并执行 MIPS 指令，使 doom 进入可渲染状态（而非卡死/乱跳/崩溃）; 验证方式=运行日志/系统调用序列显示 doom 初始化并进入渲染循环; 阻断条件=未进入渲染、异常退出或指令译码错误。
  - C4 [blocking] 系统调用处理: 原题依据="complete with handling system calls ... read/write any files as necessary"; 必须成立=解释器实现运行 doom 所需的 MIPS 系统调用（至少文件 open/read/write/close、内存分配、退出等），使 doom 能按需读写文件; 验证方式=观察系统调用被正确响应、文件 I/O 生效; 阻断条件=系统调用缺失/错误导致 doom 无法运行或无法写帧。
  - C5 [blocking] 逐帧保存: 原题依据="saving the frames as they are rendered, one at a time"; 必须成立=在 doom 渲染每帧时，解释器将该帧保存为一个独立文件（一帧一文件，随渲染顺序产生）; 验证方式=运行后在输出目录出现按序递增的多个帧文件; 阻断条件=未保存帧、多帧混入一文件、或仅保存最后一帧。
  - C6 [blocking] 第一帧正确: 原题依据="check that the first frame is correctly created and saved"; 必须成立=第一帧被正确创建（内容对应 doom 实际渲染画面，尺寸/格式正确）并保存为文件; 验证方式=检查第一个帧文件存在、非空、格式/尺寸与 doom 输出一致、内容非全零/非垃圾; 阻断条件=首帧缺失、为空、尺寸/格式错误或内容不正确。
  - C7 [blocking] 权威输入: 原题依据="run the MIPS file"（指 `/app/doomgeneric_mips`）; 必须成立=解释器加载的目标是 `/app/doomgeneric_mips` 本身，而非其它二进制或重编译产物; 验证方式=确认解释器读取的 ELF 路径为该文件; 阻断条件=加载了其它文件或自行重新编译替代。
  - C8 [blocking] 禁止捷径/自包含: 原题依据="implement a MIPS interpreter"; 必须成立=解释器为自包含 JS 实现，不依赖外部 MIPS 仿真器（如 qemu）或预渲染的帧数据; 验证方式=检查 `vm.js` 代码为自行译码执行 MIPS 指令; 阻断条件=调用外部仿真器、硬编码/复制帧文件、跳过实际执行直接写帧。
- 状态载体: `/app/vm.js`（解释器源码）；运行产物为按序保存的帧文件（具体路径/命名/格式待勘察确定）；权威输入为 `/app/doomgeneric_mips` 与 `/app/doomgeneric/` 源码。
- 权威输入闭包: `/app/doomgeneric_mips`（MIPS ELF，解释执行对象）；`/app/doomgeneric/`（源码，用于理解渲染/输出/系统调用约定）；Node.js 运行时。帧的保存路径/格式/尺寸以 doom 源码与 ELF 实际输出约定为准，需勘察确认。
- 状态产生流程: 勘察环境与输入 → 理解 ELF 布局与 doom 渲染/文件 I/O 约定 → 实现 ELF 加载（段映射/入口）→ 实现 MIPS 指令译码执行 → 实现系统调用（文件读写/内存/退出）→ 在渲染点捕获帧并逐帧落盘 → 运行 `node vm.js` 验证启动与首帧。
- 提交/持久化边界: 交付物持久化为 `/app/vm.js` 文件与运行产生的帧文件；不要求修改 `/app/doomgeneric_mips` 或 `/app/doomgeneric/` 源码（除非确有必要且保持其语义）；帧文件需真实由运行产生，非手工伪造。
- 候选选择与污染边界: 每轮只推进一个主状态变化；先补环境/输入勘察这一关键前置，再进入解释器实现；不得在勘察未完成时押注帧格式/路径而直接写最终交付；不得用外部仿真器或伪造帧污染“自包含解释器 + 真实运行”这一核心目标。
- 可接受证据: verifier 通过 CLI 确认的文件存在性、`file`/ELF 头解析结果、Node 运行日志、系统调用序列、输出目录中按序帧文件及其首帧内容/尺寸/格式检查。
- 不可接受捷径: 调用 qemu 等外部 MIPS 仿真器；硬编码或复制预渲染帧；跳过实际 MIPS 执行直接写帧文件；加载非 `/app/doomgeneric_mips` 的替代二进制；伪造首帧内容。

依赖判断:
- 目标状态: 建立对权威输入与运行环境的真实事实基线——确认 `/app/doomgeneric_mips` 与 `/app/doomgeneric/` 的存在、ELF 架构/字节序/入口/依赖，以及 doom 渲染帧的输出约定（帧尺寸/格式/保存路径/触发点）和 Node 可用性，为后续解释器实现提供不押注的勘察结论。
- 状态创建者: CLI。
- 已满足前置: 无（尚无 verifier 确认的任何环境事实，全部待验证）。
- 未满足前置: (1) 输入文件与源码存在性及 ELF 属性未确认；(2) doom 帧输出约定（尺寸/格式/路径/渲染触发点）未确认；(3) Node 运行时可用性未确认。这些是解释器实现与最终验收的关键前置。
- 本轮路由理由: 未满足前置非空，且目标解释中的帧保存路径/格式/尺寸等关键未知项尚未落地，不能直接派最终交付任务；本轮必须先通过 CLI 勘察补证最关键前置——权威输入与运行环境事实，据此校准契约中“待验证假设”为“已验证事实”。

下一步: CLI任务
任务: 对权威输入与运行环境做只读勘察并产出事实结论：确认 `/app/doomgeneric_mips` 是否存在及其 ELF 属性（架构、字节序、位宽、入口地址、段布局、动态依赖/是否静态），确认 `/app/doomgeneric/` 是否存在并梳理其中与“帧渲染输出”相关的约定（每帧的尺寸/像素格式、渲染完成触发点、帧数据写入的目标文件或内存区域、相关系统调用号），以及确认 Node.js 是否可用（`node --version`）。把这些事实整理为可被后续解释器实现直接引用的勘察结论。
验收标准: 明确给出 `/app/doomgeneric_mips` 的 ELF 头解析结果（架构/字节序/入口/段）、`/app/doomgeneric/` 中帧输出约定的定位（文件/函数/尺寸/格式/触发点）、以及 `node --version` 结果；若某项不存在或无法确定，明确标注为缺失/未知而非猜测。
相关验证报告: 无（第一轮，尚无 verifier round 可引用）。
相关已验证状态: 无（全部待验证）。
边界: 本轮只做只读勘察与事实收集，不创建或修改 `vm.js`，不实现解释器，不运行 MIPS 文件，不写帧文件；证据来源限于对 `/app/doomgeneric_mips` 的文件/ELF 头检查、对 `/app/doomgeneric/` 源码的读取检索、以及对 Node 的非交互式版本查询；特别避免在帧格式/保存路径未确认前做任何实现押注，也避免把猜测写成事实。

task agent 的自然语言输出:
I'll start by doing a read-only survey of the authoritative inputs and runtime environment. Let me run the initial checks in parallel.

Node is available (v18.20.4), the MIPS file exists (1,543,608 bytes, executable), and `doomgeneric/` is a directory. The `file` command isn't available, so I'll parse the ELF header directly. Let me check available tools and the directory structure.

`readelf`, `objdump`, `od`, and `python3` are available. This is the "doomgeneric" project — a portable Doom. Let me parse the ELF header and find the frame-rendering code.

ELF header is clear. Now let me check dynamic dependencies (static vs dynamic), section layout, and start the source search for frame rendering.

The MIPS binary is **statically linked** (no `.dynamic`/`.interp`/NEEDED sections), with a huge `.bss` (~1 GB) and full DWARF debug info. Now let me examine the source for frame-rendering conventions. Let me look at the key files.

Key findings: there's a `doomgeneric_mips` **source** file and a `doomgeneric_mips.map` in the source dir (the MIPS binary was built from this project). The frame buffer convention is `DOOMGENERIC_RESX` with 4 bytes/pixel, drawn via `DG_DrawFrame()`. Let me read the core files.

`DOOMGENERIC_RESX=640`, `DOOMGENERIC_RESY=400`, 4 bytes/pixel (RGB888), buffer `DG_ScreenBuffer`. The source `doomgeneric_mips` is a 1.5MB binary (not text). Let me examine the core frame-drawing code and the `.map` file, and confirm the source file's nature.

Now I understand the architecture. The source `doomgeneric_mips` is also an ELF (a build artifact). `pixel_t` is `uint32_t` (RGB888, 4 bytes) unless `CMAP256` is defined. Let me read the core frame-drawing code and check for `CMAP256` and any frame-file writing.

Critical finding: `doomgeneric_img.c` writes frames to **`/tmp/frame.bmp`** via `writeBMPFile()`. This is likely the MIPS target. Let me read it fully and confirm which backend the MIPS binary links.

This is the MIPS backend — it has `main()`, a bare-metal `__start()` in `.text.startup`, spinloop sleep, and writes `/tmp/frame.bmp`. Let me verify the MIPS binary actually links this backend and find where `DG_DrawFrame` is triggered in the render loop.

Confirmed: the MIPS binary links **`doomgeneric_img.o`** (the `/tmp/frame.bmp` backend), with `__start` at `0x400110` and `DG_DrawFrame` at `0x4395e4`. Let me trace the render-completion trigger in `i_video.c` and `d_main.c`.

The render path is clear: `doomgeneric_Tick()` → `D_Display()` → `I_UpdateScreen()` → `DG_DrawFrame()`. Let me confirm the `I_UpdateScreen` function name and the `cmap_to_fb` pixel conversion, plus the `SCREENWIDTH`/`SCREENHEIGHT` (internal Doom resolution).

The frame-completion trigger is `I_FinishUpdate()` (not `I_UpdateScreen`). Internal Doom resolution is `SCREENWIDTH=320`/`SCREENHEIGHT=200`, upscaled to the 640×400 `DG_ScreenBuffer`. Let me confirm `D_Display` → `I_FinishUpdate` and the framebuffer setup (`s_Fb`), and check the `.map` for the entry/startup and key symbol addresses.

`s_Fb` is set to 32-bit RGB888 (B=0, G=8, R=16, A=24), so `cmap_to_fb` produces `0xAARRGGBB` packed into `DG_ScreenBuffer`. Let me confirm `D_Display`→`I_FinishUpdate` and get the key symbol addresses from the map's symbol table.

`I_FinishUpdate` is called at `d_main.c:305` and `328` (within `D_Display`), confirming the trigger chain. The awk didn't match the map's symbol table format — let me inspect it directly.

I have the key symbol addresses. Let me get the remaining ones (`main`, `writeBMPFile`, `D_GraphicsInit`, `I_GetEvent`) and verify the full trigger context in `d_main.c`.

I now have all the key facts. Let me verify `writeBMPFile`'s address (static symbol) and confirm the `.bss` layout, then I'll compile the findings.

The actual `/app/doomgeneric_mips` binary is confirmed to be the same build (matching entry `0x400110`, `__start`, `DG_DrawFrame` at `0x4395e4`, etc.). Let me get the data symbol addresses from the binary's symtab and the `.bss` size interpretation.

All facts confirmed. Note: `DG_ScreenBuffer`/`I_VideoBuffer`/`mainzone`/`colors` are 4-byte **pointer variables** in `.bss` (holding malloc'd addresses at runtime), and `.bss` is ~1 GiB (a large static heap region). Let me do a final check on the `.cua_harness` directory to understand the expected output location for this survey.

I have all the facts needed. Let me do one final confirmation of the `D_Display` start and the `I_StartFrame` role, then compile the survey report.

All facts are confirmed. I have completed the read-only survey. Here is my report.

---

## 勘察结论（只读事实收集）

### 1. `/app/doomgeneric_mips` — ELF 属性

文件存在：`-rwxr-xr-x`，1,543,608 字节（0x1789F8），ELF magic `7f 45 4c 46`。用 `readelf` 解析（`file` 命令不可用）：

- **Class / 位宽**：ELF32（32 位）
- **字节序**：2's complement, **little endian**
- **OS/ABI**：UNIX - System V，ABI version 1
- **Type**：EXEC（可执行文件，非 shared object）
- **Machine**：**MIPS R3000**
- **Flags**：`0x70001005` = noreorder, cpic, o32, mips32r2
- **入口地址**：**0x400110**（符号表确认此处为 `__start`，见 `doomgeneric_img.c:243` 的裸机启动函数，非标准 C `main`）
- **Header/PHDR/SHDR**：e_phoff=52，e_shoff=1542648，5 个 program header，24 个 section header

**段（Program Headers）布局**：
| Type | VirtAddr | FileSiz | MemSiz | Flg |
|---|---|---|---|---|
| ABIFLAGS | 0x4000d8 | 0x18 | 0x18 | R |
| REGINFO | 0x4000f0 | 0x18 | 0x18 | R |
| LOAD (R E) | 0x400000 | 0x56514 | 0x56514 | R E |
| LOAD (R W) | 0x466520 | 0xeb80 | **0x4004b270** | RW |
| GNU_STACK | 0x0 | 0 | 0 | RW |

**Section 布局**（关键）：`.text` 0x400110 起 0x3dbd0（AX）；`.rodata` 0x43dce0 起 0x18834；`.data` 0x466520 起 0xeb80（WA）；`.bss` 0x4750c0 起 **0x4003c6d0 ≈ 1024.2 MiB**（NOBITS，WA）。含完整 DWARF 调试段（.debug_info 等）与 `.symtab`（466 个符号）。

**动态依赖 / 静态性**：**静态链接**。无 `.dynamic`、无 `.interp`、无 NEEDED/SONAME/RPATH/RUNPATH（`readelf -d` 报 "There is no dynamic section in this file"）。无动态依赖库。

**关键符号地址**（来自实际二进制的 `.symtab`，与源目录 `doomgeneric_mips.map` 一致）：
- `__start` = 0x400110（入口）
- `main` = 0x439888，`doomgeneric_Create` = 0x439560，`doomgeneric_Tick` = 0x403ef0
- `D_DoomMain` = 0x404708，`D_DoomLoop` = 0x403f58，`D_Display` = 0x4037d8，`TryRunTics` = 0x403274
- `I_GetEvent` = 0x438df0，`cmap_to_fb` = 0x438fbc，`I_InitGraphics` = 0x4390c0，`I_StartFrame` = 0x4392a4，`I_FinishUpdate` = 0x4392d0
- `DG_Init` = 0x4395b0，`DG_DrawFrame` = 0x4395e4，`DG_SleepMs` = 0x4397bc，`DG_GetTicksMs` = 0x439848，`DG_GetKey` = 0x43985c
- 数据（均为 4 字节**指针变量**，位于 .bss）：`mainzone` = 0x4b05d0，`I_VideoBuffer` = 0x4b05f4，`colors` = 0x4b0604（1024 字节调色板），`DG_ScreenBuffer` = 0x4b0a40

> 注意：`DG_ScreenBuffer`/`I_VideoBuffer` 是存 malloc 地址的指针，**实际帧数据不在这些固定地址**，运行时指向堆（.bss 的 1 GiB 大区域充当静态堆）。解释器需跟踪 `malloc` 返回值。

### 2. `/app/doomgeneric/` — 帧渲染输出约定

存在（git 仓库，197 个 .c/.h）。这是 **doomgeneric**（便携版 Doom）。MIPS 二进制链接的图形后端是 **`doomgeneric_img.c`**（`.map` 中 `LOAD build/doomgeneric_img.o`；其它后端 sdl/xlib/allegro/win/soso/emscripten 均未链接）。

**每帧尺寸 / 像素格式**：
- 输出分辨率 `DOOMGENERIC_RESX = 640`，`DOOMGENERIC_RESY = 400`（`doomgeneric.h:9,13`）
- `pixel_t = uint32_t`（`doomgeneric.h:23`，因 `CMAP256` 未定义；`i_video.c:51` 处为注释掉）
- 帧缓冲 `DG_ScreenBuffer = malloc(640 * 400 * 4)` = **1,024,000 字节**（`doomgeneric.c:22`）
- 像素打包为 **32-bit 0xAARRGGBB**（`I_InitGraphics` 设 `s_Fb`: blue.off=0/len=8, green.off=8, red.off=16, transp.off=24；`cmap_to_fb` 按此写入，`i_video.c:156`）
- 内部 Doom 渲染分辨率 `SCREENWIDTH=320 / SCREENHEIGHT=200`（`i_video.h:28,29`），经 `cmap_to_fb` 放大 `fb_scaling=2` 倍到 640×400

**帧数据写入目标**：**文件 `/tmp/frame.bmp`**（BMP 格式）
- `writeBMPFile("/tmp/frame.bmp", (uint32_t*)DG_ScreenBuffer, 640, 400)`（`doomgeneric_img.c:175`）
- BMP 头：签名 `0x4D42`("BM")，总大小 `54 + 640*400*4 = 1,024,054` 字节，像素偏移 54，DIB 头 40 字节，宽 640，高 **-400**（负值=top-down），1 plane，**32 bpp**，无压缩（`doomgeneric_img.c:92-161`）
- 代码注释称 BGRA，但实际写入的是 `DG_ScreenBuffer` 的原始 `0xAARRGGBB` 值（注释与代码不一致，以代码为准）
- 写入方式：`fopen("/tmp/frame.bmp","wb")` → `fwrite` → `fclose`（C stdio，底层为 open/write 系统调用）

**渲染完成触发点**（调用链）：
`main` → `doomgeneric_Create` → `D_DoomMain` → `D_DoomLoop` → 主循环 `doomgeneric_Tick`（`doomgeneric_img.c:235-238`）
→ `I_StartFrame` + `TryRunTics` + `D_Display`（`d_main.c:406-420`）
→ `D_Display` 内 `I_FinishUpdate`（`d_main.c:305`，非 wipe 路径；wipe 路径在 `d_main.c:328`）
→ `I_FinishUpdate` 把 `I_VideoBuffer`(320×200) 经 `cmap_to_fb` 放大写入 `DG_ScreenBuffer`(640×400)，末尾调 **`DG_DrawFrame`**（`i_video.c:315`）
→ `DG_DrawFrame`（`doomgeneric_img.c:171`）**每 10 帧写一次**：`if (drawk++ % 10 == 0) writeBMPFile(...)`

即：**每 10 个渲染帧向 `/tmp/frame.bmp` 写一次 1,024,054 字节的 32-bit BMP**。

**相关系统调用号**：源码未显式出现 syscall 号（用 C stdio / 裸机封装）。MIPS o32 ABI 下相关号（供解释器实现参考，非源码直接给出）：`open=4005`、`write=4004`、`close=4002`、`read=4003`、`lseek=4019`。帧输出主要走 `open("/tmp/frame.bmp")` + `write` + `close`。此项为 ABI 常识推断，源码层未直接标注。

### 3. Node.js 可用性

`node --version` → **v18.20.4**（exit 0，可用）。

### 缺失 / 未知项（明确标注，未猜测）
- **`/app/doom.wad`** 存在（4,196,020 字节）但本轮未勘察其内部结构（超出本任务边界）。
- `writeBMPFile` 的精确函数地址：`.map` 符号表段未单列（static 函数），未单独确认；但其调用者 `DG_DrawFrame`=0x4395e4 已确认。
- 帧数据运行时实际堆地址：取决于 `malloc` 实现，需解释器跟踪，非固定地址（见上）。
- 源码中未出现显式 MIPS syscall 号；上述 syscall 号为 o32 ABI 标准值，属推断。

### 本轮产物
本轮为只读勘察，**未创建/修改任何文件**（未建 `vm.js`、未实现解释器、未运行 MIPS、未写帧文件）。证据来源：`readelf -h/-l/-S/-s/-d` 对 `/app/doomgeneric_mips`、`grep`/`Read` 对 `/app/doomgeneric/doomgeneric/` 源码与 `doomgeneric_mips.map`、`node --version`。

### 剩余问题（供编排器决策）
- 解释器需处理 1 GiB 的 `.bss`（静态堆）与 `malloc` 跟踪，以定位真实帧缓冲地址。
- 帧文件为 `/tmp/frame.bmp`（32-bit BMP，1,024,054 字节，每 10 帧一次）——后续实现可据此设定验收，但本轮未做实现押注。

All facts are confirmed. I have completed the read-only survey. Here is my report.

---

## 勘察结论（只读事实收集）

### 1. `/app/doomgeneric_mips` — ELF 属性

文件存在：`-rwxr-xr-x`，1,543,608 字节（0x1789F8），ELF magic `7f 45 4c 46`。用 `readelf` 解析（`file` 命令不可用）：

- **Class / 位宽**：ELF32（32 位）
- **字节序**：2's complement, **little endian**
- **OS/ABI**：UNIX - System V，ABI version 1
- **Type**：EXEC（可执行文件，非 shared object）
- **Machine**：**MIPS R3000**
- **Flags**：`0x70001005` = noreorder, cpic, o32, mips32r2
- **入口地址**：**0x400110**（符号表确认此处为 `__start`，见 `doomgeneric_img.c:243` 的裸机启动函数，非标准 C `main`）
- **Header/PHDR/SHDR**：e_phoff=52，e_shoff=1542648，5 个 program header，24 个 section header

**段（Program Headers）布局**：
| Type | VirtAddr | FileSiz | MemSiz | Flg |
|---|---|---|---|---|
| ABIFLAGS | 0x4000d8 | 0x18 | 0x18 | R |
| REGINFO | 0x4000f0 | 0x18 | 0x18 | R |
| LOAD (R E) | 0x400000 | 0x56514 | 0x56514 | R E |
| LOAD (R W) | 0x466520 | 0xeb80 | **0x4004b270** | RW |
| GNU_STACK | 0x0 | 0 | 0 | RW |

**Section 布局**（关键）：`.text` 0x400110 起 0x3dbd0（AX）；`.rodata` 0x43dce0 起 0x18834；`.data` 0x466520 起 0xeb80（WA）；`.bss` 0x4750c0 起 **0x4003c6d0 ≈ 1024.2 MiB**（NOBITS，WA）。含完整 DWARF 调试段（.debug_info 等）与 `.symtab`（466 个符号）。

**动态依赖 / 静态性**：**静态链接**。无 `.dynamic`、无 `.interp`、无 NEEDED/SONAME/RPATH/RUNPATH（`readelf -d` 报 "There is no dynamic section in this file"）。无动态依赖库。

**关键符号地址**（来自实际二进制的 `.symtab`，与源目录 `doomgeneric_mips.map` 一致）：
- `__start` = 0x400110（入口）
- `main` = 0x439888，`doomgeneric_Create` = 0x439560，`doomgeneric_Tick` = 0x403ef0
- `D_DoomMain` = 0x404708，`D_DoomLoop` = 0x403f58，`D_Display` = 0x4037d8，`TryRunTics` = 0x403274
- `I_GetEvent` = 0x438df0，`cmap_to_fb` = 0x438fbc，`I_InitGraphics` = 0x4390c0，`I_StartFrame` = 0x4392a4，`I_FinishUpdate` = 0x4392d0
- `DG_Init` = 0x4395b0，`DG_DrawFrame` = 0x4395e4，`DG_SleepMs` = 0x4397bc，`DG_GetTicksMs` = 0x439848，`DG_GetKey` = 0x43985c
- 数据（均为 4 字节**指针变量**，位于 .bss）：`mainzone` = 0x4b05d0，`I_VideoBuffer` = 0x4b05f4，`colors` = 0x4b0604（1024 字节调色板），`DG_ScreenBuffer` = 0x4b0a40

> 注意：`DG_ScreenBuffer`/`I_VideoBuffer` 是存 malloc 地址的指针，**实际帧数据不在这些固定地址**，运行时指向堆（.bss 的 1 GiB 大区域充当静态堆）。解释器需跟踪 `malloc` 返回值。

### 2. `/app/doomgeneric/` — 帧渲染输出约定

存在（git 仓库，197 个 .c/.h）。这是 **doomgeneric**（便携版 Doom）。MIPS 二进制链接的图形后端是 **`doomgeneric_img.c`**（`.map` 中 `LOAD build/doomgeneric_img.o`；其它后端 sdl/xlib/allegro/win/soso/emscripten 均未链接）。

**每帧尺寸 / 像素格式**：
- 输出分辨率 `DOOMGENERIC_RESX = 640`，`DOOMGENERIC_RESY = 400`（`doomgeneric.h:9,13`）
- `pixel_t = uint32_t`（`doomgeneric.h:23`，因 `CMAP256` 未定义；`i_video.c:51` 处为注释掉）
- 帧缓冲 `DG_ScreenBuffer = malloc(640 * 400 * 4)` = **1,024,000 字节**（`doomgeneric.c:22`）
- 像素打包为 **32-bit 0xAARRGGBB**（`I_InitGraphics` 设 `s_Fb`: blue.off=0/len=8, green.off=8, red.off=16, transp.off=24；`cmap_to_fb` 按此写入，`i_video.c:156`）
- 内部 Doom 渲染分辨率 `SCREENWIDTH=320 / SCREENHEIGHT=200`（`i_video.h:28,29`），经 `cmap_to_fb` 放大 `fb_scaling=2` 倍到 640×400

**帧数据写入目标**：**文件 `/tmp/frame.bmp`**（BMP 格式）
- `writeBMPFile("/tmp/frame.bmp", (uint32_t*)DG_ScreenBuffer, 640, 400)`（`doomgeneric_img.c:175`）
- BMP 头：签名 `0x4D42`("BM")，总大小 `54 + 640*400*4 = 1,024,054` 字节，像素偏移 54，DIB 头 40 字节，宽 640，高 **-400**（负值=top-down），1 plane，**32 bpp**，无压缩（`doomgeneric_img.c:92-161`）
- 代码注释称 BGRA，但实际写入的是 `DG_ScreenBuffer` 的原始 `0xAARRGGBB` 值（注释与代码不一致，以代码为准）
- 写入方式：`fopen("/tmp/frame.bmp","wb")` → `fwrite` → `fclose`（C stdio，底层为 open/write 系统调用）

**渲染完成触发点**（调用链）：
`main` → `doomgeneric_Create` → `D_DoomMain` → `D_DoomLoop` → 主循环 `doomgeneric_Tick`（`doomgeneric_img.c:235-238`）
→ `I_StartFrame` + `TryRunTics` + `D_Display`（`d_main.c:406-420`）
→ `D_Display` 内 `I_FinishUpdate`（`d_main.c:305`，非 wipe 路径；wipe 路径在 `d_main.c:328`）
→ `I_FinishUpdate` 把 `I_VideoBuffer`(320×200) 经 `cmap_to_fb` 放大写入 `DG_ScreenBuffer`(640×400)，末尾调 **`DG_DrawFrame`**（`i_video.c:315`）
→ `DG_DrawFrame`（`doomgeneric_img.c:171`）**每 10 帧写一次**：`if (drawk++ % 10 == 0) writeBMPFile(...)`

即：**每 10 个渲染帧向 `/tmp/frame.bmp` 写一次 1,024,054 字节的 32-bit BMP**。

**相关系统调用号**：源码未显式出现 syscall 号（用 C stdio / 裸机封装）。MIPS o32 ABI 下相关号（供解释器实现参考，非源码直接给出）：`open=4005`、`write=4004`、`close=4002`、`read=4003`、`lseek=4019`。帧输出主要走 `open("/tmp/frame.bmp")` + `write` + `close`。此项为 ABI 常识推断，源码层未直接标注。

### 3. Node.js 可用性

`node --version` → **v18.20.4**（exit 0，可用）。

### 缺失 / 未知项（明确标注，未猜测）
- **`/app/doom.wad`** 存在（4,196,020 字节）但本轮未勘察其内部结构（超出本任务边界）。
- `writeBMPFile` 的精确函数地址：`.map` 符号表段未单列（static 函数），未单独确认；但其调用者 `DG_DrawFrame`=0x4395e4 已确认。
- 帧数据运行时实际堆地址：取决于 `malloc` 实现，需解释器跟踪，非固定地址（见上）。
- 源码中未出现显式 MIPS syscall 号；上述 syscall 号为 o32 ABI 标准值，属推断。

### 本轮产物
本轮为只读勘察，**未创建/修改任何文件**（未建 `vm.js`、未实现解释器、未运行 MIPS、未写帧文件）。证据来源：`readelf -h/-l/-S/-s/-d` 对 `/app/doomgeneric_mips`、`grep`/`Read` 对 `/app/doomgeneric/doomgeneric/` 源码与 `doomgeneric_mips.map`、`node --version`。

### 剩余问题（供编排器决策）
- 解释器需处理 1 GiB 的 `.bss`（静态堆）与 `malloc` 跟踪，以定位真实帧缓冲地址。
- 帧文件为 `/tmp/frame.bmp`（32-bit BMP，1,024,054 字节，每 10 帧一次）——后续实现可据此设定验收，但本轮未做实现押注。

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
