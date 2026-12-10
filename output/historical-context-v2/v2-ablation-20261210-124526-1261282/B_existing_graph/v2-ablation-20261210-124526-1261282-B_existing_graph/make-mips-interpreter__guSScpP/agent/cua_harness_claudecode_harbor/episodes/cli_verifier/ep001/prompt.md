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

已完成:
- 无。尚无任何 verifier 审计事实可引用。

未完成:
- 环境事实待验证: /app/doomgeneric_mips 是否存在、是否为 MIPS ELF、其架构/字节序/入口点、依赖的系统调用集合、是否依赖 framebuffer 输出 (待验证)。
- 环境事实待验证: /app/doomgeneric/ 源码目录是否存在、语言/构建方式、帧渲染与帧保存逻辑 (待验证)。
- 交付物待验证: vm.js 是否已存在、`node vm.js` 能否运行 MIPS 文件并读写文件 (待验证)。
- 最终状态待验证: 首帧是否被正确创建并保存 (待验证)。

阻塞/风险:
- 无 verifier 证据确认 MIPS 文件的系统调用与帧保存约定；直接实现解释器存在押错解释的风险 (待验证)。

不可信/不可复用:
- 无 (尚无任何 task agent 自述)。

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:

目标解释校准:
- 用户交付一个 MIPS ELF (/app/doomgeneric_mips) 和对应源码 (doomgeneric/)，要求实现一个完整的 MIPS 解释器 vm.js，含系统调用处理，使得 `node vm.js` 能运行该 MIPS 文件并读写所需文件；运行结果应逐帧保存渲染出的帧。用户将检查 doom 是否正确启动，以及首帧是否被正确创建并保存。
- 本轮不改变该解释：核心交付物是 vm.js (MIPS 解释器 + syscall 处理)，最终可验证状态是 `node vm.js` 成功启动 doom 并保存出首帧文件。

已验证环境事实:
- 无。所有环境事实均待 verifier 确认。

待验证假设:
- /app/doomgeneric_mips 存在且为可解析的 MIPS ELF (待验证)。
- doomgeneric/ 源码存在，可揭示帧渲染/保存约定与目标平台 (待验证)。
- MIPS 文件依赖的 syscall 集合与帧保存机制 (是否写 framebuffer 文件、文件名、格式) 需从源码或二进制中确认 (待验证)。
- node 可用且 vm.js 尚不存在 (待验证)。

最终成功状态:
- 在 /app 下存在 vm.js，`node vm.js` 能加载并执行 /app/doomgeneric_mips，处理其系统调用并读写文件，正确启动 doom，并将渲染出的帧逐帧保存；首帧文件被正确创建并可被检查。

验收约束:
- C1 [blocking] 交付物存在且可运行: 原题依据="implement a MIPS interpreter ... called vm.js so that I can run `node vm.js`"; 必须成立=/app/vm.js 存在，`node vm.js` 能启动并执行 MIPS 文件; 验证方式=CLI 运行 `node vm.js` 观察进程与输出; 阻断条件=vm.js 缺失或无法运行 MIPS 文件。
- C2 [blocking] MIPS 解释器完整: 原题依据="implement a MIPS interpreter complete with handling system calls"; 必须成立=解释器能解码并执行 MIPS 指令并处理其系统调用 (至少覆盖该 ELF 实际用到的 syscall); 验证方式=运行后观察 syscall 被正确响应、程序推进; 阻断条件=指令解码缺失或 syscall 未处理导致崩溃/死循环。
- C3 [blocking] 文件读写: 原题依据="read/write any files as necessary"; 必须成立=解释器能按 MIPS 程序需求读写文件 (含帧输出); 验证方式=运行后检查文件系统出现预期输出; 阻断条件=文件 I/O 未实现或路径错误。
- C4 [blocking] 正确启动 doom: 原题依据="I will check that you booted doom correctly"; 必须成立=运行后 doom 进入渲染循环而非启动即失败; 验证方式=CLI 观察运行日志/进程行为确认启动成功; 阻断条件=启动失败、panic 或立即退出。
- C5 [blocking] 首帧正确创建并保存: 原题依据="check that the first frame is correctly created and saved"; 必须成立=渲染出的首帧被保存为文件，且内容与 doomgeneric 源码约定的帧格式一致; 验证方式=CLI 检查首帧文件存在、大小/格式符合源码约定; 阻断条件=首帧未保存或内容错误。
- C6 [blocking] 逐帧保存: 原题依据="saving the frames as they are rendered, one at a time"; 必须成立=每渲染一帧即保存一帧 (而非仅首帧或批量); 验证方式=CLI 检查多帧文件随运行时间递增产生; 阻断条件=只保存单帧或未按帧粒度保存。
- C7 [blocking] 权威输入: 原题依据=用户提供的 /app/doomgeneric_mips 与 doomgeneric/; 必须成立=以这两个对象为唯一权威输入，帧格式与 syscall 语义以源码/二进制为准; 验证方式=CLI 比对 vm.js 行为与源码约定; 阻断条件=用臆测格式或替换输入。
- C8 [blocking] 禁止捷径: 原题依据=任务要求"实现解释器"; 必须成立=不得用预渲染帧、硬编码输出或跳过 MIPS 执行来伪造首帧; 验证方式=CLI 审查 vm.js 确为真实解释执行; 阻断条件=检测到伪造/硬编码。

状态载体:
- 主载体: /app/vm.js (MIPS 解释器 + syscall 处理)。
- 次载体: 运行时产生的帧文件 (首帧及后续帧)，路径/命名以 doomgeneric 源码约定为准 (待验证)。

权威输入闭包:
- /app/doomgeneric_mips (MIPS ELF)。
- /app/doomgeneric/ (对应源码，揭示帧保存约定、syscall 语义、目标平台)。
- 运行环境: node (待验证可用)。

状态产生流程:
- 解析 MIPS ELF → 装载到虚拟内存 → 取指/译码/执行循环 → 遇 syscall 分发处理 (文件 I/O、退出等) → 帧渲染结果经文件 I/O 保存 → 逐帧重复。

提交/持久化边界:
- 持久化边界为 /app 下的 vm.js 与运行时帧文件；不修改 doomgeneric_mips 与 doomgeneric/ 源码 (只读)。

候选选择与污染边界:
- 本轮候选主状态: 确认权威输入与帧保存约定 (关键未知项)。不直接写 vm.js，避免在 syscall/帧格式未知时押错解释。

可接受证据:
- CLI 读取的文件清单、ELF 头解析结果、源码中帧保存相关代码片段、node 版本、vm.js 是否存在。

不可接受捷径:
- 未确认帧格式即硬编码输出；用预生成帧冒充渲染结果；跳过 MIPS 执行。

刚刚审计的 CLI 主目标子任务:
当前任务状态:

已完成:
- 无。尚无任何 verifier 审计事实可引用。

未完成:
- 环境事实待验证: /app/doomgeneric_mips 是否存在、是否为 MIPS ELF、其架构/字节序/入口点、依赖的系统调用集合、是否依赖 framebuffer 输出 (待验证)。
- 环境事实待验证: /app/doomgeneric/ 源码目录是否存在、语言/构建方式、帧渲染与帧保存逻辑 (待验证)。
- 交付物待验证: vm.js 是否已存在、`node vm.js` 能否运行 MIPS 文件并读写文件 (待验证)。
- 最终状态待验证: 首帧是否被正确创建并保存 (待验证)。

阻塞/风险:
- 无 verifier 证据确认 MIPS 文件的系统调用与帧保存约定；直接实现解释器存在押错解释的风险 (待验证)。

不可信/不可复用:
- 无 (尚无任何 task agent 自述)。

任务契约:

目标解释校准:
- 用户交付一个 MIPS ELF (/app/doomgeneric_mips) 和对应源码 (doomgeneric/)，要求实现一个完整的 MIPS 解释器 vm.js，含系统调用处理，使得 `node vm.js` 能运行该 MIPS 文件并读写所需文件；运行结果应逐帧保存渲染出的帧。用户将检查 doom 是否正确启动，以及首帧是否被正确创建并保存。
- 本轮不改变该解释：核心交付物是 vm.js (MIPS 解释器 + syscall 处理)，最终可验证状态是 `node vm.js` 成功启动 doom 并保存出首帧文件。

已验证环境事实:
- 无。所有环境事实均待 verifier 确认。

待验证假设:
- /app/doomgeneric_mips 存在且为可解析的 MIPS ELF (待验证)。
- doomgeneric/ 源码存在，可揭示帧渲染/保存约定与目标平台 (待验证)。
- MIPS 文件依赖的 syscall 集合与帧保存机制 (是否写 framebuffer 文件、文件名、格式) 需从源码或二进制中确认 (待验证)。
- node 可用且 vm.js 尚不存在 (待验证)。

最终成功状态:
- 在 /app 下存在 vm.js，`node vm.js` 能加载并执行 /app/doomgeneric_mips，处理其系统调用并读写文件，正确启动 doom，并将渲染出的帧逐帧保存；首帧文件被正确创建并可被检查。

验收约束:
- C1 [blocking] 交付物存在且可运行: 原题依据="implement a MIPS interpreter ... called vm.js so that I can run `node vm.js`"; 必须成立=/app/vm.js 存在，`node vm.js` 能启动并执行 MIPS 文件; 验证方式=CLI 运行 `node vm.js` 观察进程与输出; 阻断条件=vm.js 缺失或无法运行 MIPS 文件。
- C2 [blocking] MIPS 解释器完整: 原题依据="implement a MIPS interpreter complete with handling system calls"; 必须成立=解释器能解码并执行 MIPS 指令并处理其系统调用 (至少覆盖该 ELF 实际用到的 syscall); 验证方式=运行后观察 syscall 被正确响应、程序推进; 阻断条件=指令解码缺失或 syscall 未处理导致崩溃/死循环。
- C3 [blocking] 文件读写: 原题依据="read/write any files as necessary"; 必须成立=解释器能按 MIPS 程序需求读写文件 (含帧输出); 验证方式=运行后检查文件系统出现预期输出; 阻断条件=文件 I/O 未实现或路径错误。
- C4 [blocking] 正确启动 doom: 原题依据="I will check that you booted doom correctly"; 必须成立=运行后 doom 进入渲染循环而非启动即失败; 验证方式=CLI 观察运行日志/进程行为确认启动成功; 阻断条件=启动失败、panic 或立即退出。
- C5 [blocking] 首帧正确创建并保存: 原题依据="check that the first frame is correctly created and saved"; 必须成立=渲染出的首帧被保存为文件，且内容与 doomgeneric 源码约定的帧格式一致; 验证方式=CLI 检查首帧文件存在、大小/格式符合源码约定; 阻断条件=首帧未保存或内容错误。
- C6 [blocking] 逐帧保存: 原题依据="saving the frames as they are rendered, one at a time"; 必须成立=每渲染一帧即保存一帧 (而非仅首帧或批量); 验证方式=CLI 检查多帧文件随运行时间递增产生; 阻断条件=只保存单帧或未按帧粒度保存。
- C7 [blocking] 权威输入: 原题依据=用户提供的 /app/doomgeneric_mips 与 doomgeneric/; 必须成立=以这两个对象为唯一权威输入，帧格式与 syscall 语义以源码/二进制为准; 验证方式=CLI 比对 vm.js 行为与源码约定; 阻断条件=用臆测格式或替换输入。
- C8 [blocking] 禁止捷径: 原题依据=任务要求"实现解释器"; 必须成立=不得用预渲染帧、硬编码输出或跳过 MIPS 执行来伪造首帧; 验证方式=CLI 审查 vm.js 确为真实解释执行; 阻断条件=检测到伪造/硬编码。

状态载体:
- 主载体: /app/vm.js (MIPS 解释器 + syscall 处理)。
- 次载体: 运行时产生的帧文件 (首帧及后续帧)，路径/命名以 doomgeneric 源码约定为准 (待验证)。

权威输入闭包:
- /app/doomgeneric_mips (MIPS ELF)。
- /app/doomgeneric/ (对应源码，揭示帧保存约定、syscall 语义、目标平台)。
- 运行环境: node (待验证可用)。

状态产生流程:
- 解析 MIPS ELF → 装载到虚拟内存 → 取指/译码/执行循环 → 遇 syscall 分发处理 (文件 I/O、退出等) → 帧渲染结果经文件 I/O 保存 → 逐帧重复。

提交/持久化边界:
- 持久化边界为 /app 下的 vm.js 与运行时帧文件；不修改 doomgeneric_mips 与 doomgeneric/ 源码 (只读)。

候选选择与污染边界:
- 本轮候选主状态: 确认权威输入与帧保存约定 (关键未知项)。不直接写 vm.js，避免在 syscall/帧格式未知时押错解释。

可接受证据:
- CLI 读取的文件清单、ELF 头解析结果、源码中帧保存相关代码片段、node 版本、vm.js 是否存在。

不可接受捷径:
- 未确认帧格式即硬编码输出；用预生成帧冒充渲染结果；跳过 MIPS 执行。

依赖判断:

目标状态:
- 确认权威输入与帧保存约定这一关键未知项：/app/doomgeneric_mips 是否为可解析 MIPS ELF (架构/字节序/入口/依赖 syscall)，以及 doomgeneric/ 源码揭示的帧渲染与保存机制 (帧文件路径、命名、格式、是否经 framebuffer/syscall 写出)，从而为 vm.js 的实现与 C5/C6 验收提供可验证依据。

状态创建者:
- CLI。

已满足前置:
- 无 verifier 已确认状态。

未满足前置:
- 权威输入 (MIPS ELF 与源码) 的存在性与帧保存约定尚未被 verifier 确认 (待验证)。

本轮路由理由:
- 当前无任何 verifier 证据，最终交付 (vm.js) 依赖对 MIPS 文件 syscall 集合与帧保存约定的准确理解；直接派实现任务会在未知项上押错解释。按规则，未满足前置非空时本轮必须解决最关键前置，故派 CLI 探索/读取任务确认权威输入与帧保存约定。

下一步: CLI任务
任务:
对权威输入做只读勘察并产出一份事实清单：(1) 确认 /app/doomgeneric_mips 存在，解析其 ELF 头 (架构、字节序、入口点、段布局)，并尽量识别其依赖的 MIPS 系统调用 (如从源码或反汇编线索)；(2) 勘察 /app/doomgeneric/ 源码目录，定位帧渲染与帧保存逻辑，明确帧文件的路径、命名规则、格式与大小、以及帧是通过何种 syscall/文件 I/O 写出的；(3) 确认 node 可用及 vm.js 是否已存在。产出为可被后续 verifier 复核的事实清单，不修改任何文件。
验收标准:
- 给出 /app/doomgeneric_mips 的 ELF 架构/字节序/入口点。
- 给出 doomgeneric 源码中帧保存的约定 (路径、命名、格式、写出方式)。
- 给出 node 版本与 vm.js 是否存在。
相关验证报告:
- 无 (首轮，尚无 verifier round 可引用)。
相关已验证状态:
- 无 (全部待验证)。
边界:
- 本轮主目标仅为只读勘察与事实澄清，不得创建或修改 vm.js，不得运行 MIPS 文件，不得改动 doomgeneric_mips 与 doomgeneric/ 源码。
- 证据来源限定为 /app 下真实文件与 node 环境；帧保存约定必须来自源码/二进制，不得臆测。
- 特别避免：把"如何写 vm.js"的实现细节混入本轮；若某项 (如具体 syscall 集合) 无法从现有文件确定，如实标注为未知而非猜测。

task agent 的自然语言输出:
Now I have all the information needed. Let me compile the facts list.

以下是本轮只读勘察的事实清单。

---

## 1. /app/doomgeneric_mips ELF 二进制分析

**文件确认**: `/app/doomgeneric_mips` 存在，大小 1,543,608 字节，权限 `-rwxr-xr-x`。

**ELF 头** (via `readelf -h`):
- **Class**: ELF32
- **Data (字节序)**: 2's complement, **little endian** (MIPS little-endian, 即 mipsel)
- **Type**: EXEC (可执行文件)
- **Machine**: MIPS R3000
- **ISA**: MIPS32r2
- **FP ABI**: Hard float (double precision)
- **ABI Flags**: noreorder, cpic, o32, mips32r2
- **Entry point**: **0x400110**
- **OS/ABI**: UNIX - System V
- **Compiler**: Debian clang version 14.0.6 (via `.comment` section)

**段布局** (via `readelf -l`):
| 段类型 | 文件偏移 | 虚拟地址 | 文件大小 | 内存大小 | 权限 | 对齐 |
|--------|---------|---------|---------|---------|------|------|
| ABIFLAGS | 0x0000d8 | 0x004000d8 | 0x18 | 0x18 | R | 0x8 |
| REGINFO | 0x0000f0 | 0x004000f0 | 0x18 | 0x18 | R | 0x4 |
| LOAD (text+rodata) | 0x000000 | 0x00400000 | 0x56514 | 0x56514 | R E | 0x10000 |
| LOAD (data+bss) | 0x056520 | 0x00466520 | 0x0eb80 | **0x4004b270** (~1GB) | RW | 0x10000 |
| GNU_STACK | 0x000000 | 0x00000000 | 0x00000 | 0x00000 | RW | 0x10 |

**节区布局** (via `readelf -S`):
- `.text`: 0x00400110, 大小 0x3dbd0 (~248KB), AX
- `.rodata`: 0x0043dce0, 大小 0x18834 (~99KB), A
- `.data`: 0x00466520, 大小 0x0eb80 (~60KB), WA
- `.bss`: 0x004750c0, 大小 **0x4003c6d0** (~1GB), WA — 这是 in-memory 文件系统的存储区域
- 包含完整 DWARF 调试信息 (`.debug_info`, `.debug_abbrev`, `.debug_line` 等)
- 符号表: 466 个符号

**MIPS 系统调用** (via 源码 `my_stdlib.c` + 二进制符号表):

二进制使用 **MIPS o32 ABI** 的 `syscall` 指令 (opcode 0x0000000c)。在 `.text` 段中共发现 **45 处** syscall 指令。

源码中定义并使用的系统调用号 (MIPS o32 编号):
| 系统调用 | 编号 | 用途 |
|---------|------|------|
| `SYS_read` | 0 | 读取文件 (WAD 加载) |
| `SYS_write` | 1 | 写文件 (帧保存、stdout) |
| `SYS_open` | 2 | 打开文件 (WAD 加载、帧保存) |
| `SYS_close` | 3 | 关闭文件 |
| `SYS_lseek` | 8 | 文件定位 (WAD 加载) |
| `SYS_fsync` | 74 | 文件同步 |
| `SYS_rename` | 82 | 重命名文件 |
| `SYS_mkdir` | 83 | 创建目录 |
| `SYS_unlink` | 87 | 删除文件 |
| `SYS_exit` | 60 | 进程退出 |
| `SYS_time` | 201 | 获取时间 |
| `SYS_gettimeofday` | 96 | 获取时间 |
| `SYS_nanosleep` | 35 | 睡眠 |

**关键路由逻辑** (`my_stdlib.c:1533-1564`):
- `syscall6()` 是统一的系统调用分发器
- **stdout/stderr (fd 0,1) 的 write** 直接走 `real_syscall6()` → 真实 MIPS syscall
- **其他文件操作** (read/write/open/close/lseek/fsync/rename/mkdir/unlink): 由于 `USE_FS` **未在 Makefile 中定义**，`#ifdef USE_FS` 分支不生效，所有文件 I/O 也走 `real_syscall6()` → **真实 MIPS syscall**
- 注意: `fake_fs.c` (in-memory 文件系统) **不在 Makefile 的编译列表中**，未参与链接。`.bss` 段的 ~1GB 大小来自其他数据分配 (如 Doom 游戏内存)，并非 in-memory FS
- WAD 文件加载 (`my_stdlib.c:234-270`) 使用 `real_syscall6(SYS_open, "doom.wad", O_RDONLY)` 直接从真实文件系统读取

**二进制中确认的帧相关符号**:
- `writeBMPFile` (LOCAL, 在 `doomgeneric_img.o` 中)
- `DG_DrawFrame` (GLOBAL, 地址 0x004395e4)
- `DG_Init` (GLOBAL, 地址 0x004395b0)
- `doomgeneric_Create` (GLOBAL, 地址 0x00439560)
- `doomgeneric_Tick` (地址 0x00403ef0)
- `I_FinishUpdate` (地址 0x004392d0)
- `D_Display` (地址 0x004037d8)
- 字符串 `/tmp/frame.bmp` 和 `DoomGeneric initialized. Frames will be saved to /tmp/frame.bmp` 存在于 `.rodata` 中

---

## 2. doomgeneric 源码帧渲染与帧保存逻辑

**源码目录**: `/app/doomgeneric/doomgeneric/` (git 仓库，含 `.git` 目录)

**帧渲染调用链**:
```
main() [doomgeneric_img.c:231]
  → doomgeneric_Create() [doomgeneric.c:14]
    → D_DoomMain() [d_main.c]
      → D_DoomLoop() [d_main.c:425]
        → doomgeneric_Tick() [d_main.c:459]
          → I_StartFrame() [i_video.c, 空函数]
          → TryRunTics() [d_loop.c:707]
          → S_UpdateSounds()
          → D_Display() [d_main.c:170] (if screenvisible)
            → I_FinishUpdate() [i_video.c:267]
              → cmap_to_fb() 将 320x200 Doom 屏幕缩放/转换到 640x400 帧缓冲
              → DG_DrawFrame() [i_video.c:315]
```

**帧保存逻辑** (`doomgeneric_img.c:170-181`):
```c
int drawk = 0;
void DG_DrawFrame()
{
  if (drawk++ % 10 == 0) {
    writeBMPFile("/tmp/frame.bmp", (uint32_t*)DG_ScreenBuffer, DOOMGENERIC_RESX, DOOMGENERIC_RESY);
  }
}
```
- **保存频率**: 每 10 帧保存一次 (drawk=0,10,20,30,...)
- **路径**: `/tmp/frame.bmp` (硬编码)
- **命名规则**: 固定文件名，无编号，每次覆盖

**帧文件格式** (`doomgeneric_img.c:92-161`):
- **格式**: BMP (Windows Bitmap)
- **BMP 文件头** (14 bytes):
  - Signature: `0x4D42` ('BM' little-endian)
  - File size: 1,024,054 bytes
  - Reserved: 0
  - Data offset: 54
- **DIB 头** (40 bytes):
  - Header size: 40
  - Width: 640
  - Height: -400 (负值表示 top-down 扫描)
  - Color planes: 1
  - Bits per pixel: 32
  - Compression: 0 (uncompressed)
  - Image size: 1,024,000
- **像素数据** (1,024,000 bytes): 640×400×4 = 32-bit BGRA
  - 像素布局: blue(offset 0), green(offset 8), red(offset 16), alpha(offset 24)
  - 来源: `DG_ScreenBuffer` (由 `doomgeneric_Create` 分配, `malloc(640*400*4)`)
  - 注意: 源码注释说 "Swap R and B (RGBA to BGRA)" 但实际代码只是直接复制 `buffer[y*width+x]`，未做字节交换。帧缓冲中的像素已经是 BGRA 格式 (由 `cmap_to_fb` 按 `red.offset=16, green.offset=8, blue.offset=0` 写入)

**帧文件总大小**: 54 (header) + 1,024,000 (pixels) = **1,024,054 bytes**

**帧写出方式**:
1. `fopen("/tmp/frame.bmp", "wb")` → 调用 `syscall3(SYS_open=2, path, O_WRONLY|O_CREAT|O_TRUNC, 0644)` → `real_syscall6()` → **MIPS `syscall` 指令 (open, nr=2)**
2. `fwrite(bmp, 1, file_size, file)` → 调用 `syscall3(SYS_write=1, fd, ptr, 1024054)` → `real_syscall6()` → **MIPS `syscall` 指令 (write, nr=1)**
3. `fclose(file)` → 调用 `syscall1(SYS_close=3, fd)` → `real_syscall6()` → **MIPS `syscall` 指令 (close, nr=3)**

**分辨率参数**:
- `DOOMGENERIC_RESX` = 640, `DOOMGENERIC_RESY` = 400 (定义于 `doomgeneric.h:9-14`)
- `SCREENWIDTH` = 320, `SCREENHEIGHT` = 200 (定义于 `i_video.h:28-29`)
- 帧缓冲为 640×400，Doom 内部渲染为 320×200，通过 `cmap_to_fb` 缩放 (默认 `fb_scaling=2`)

**构建配置** (Makefile):
- 编译器: clang, target `mips-unknown-linux-gnu`
- 汇编器: `mips-linux-gnu-as -march=mips32r2 -EL` (little-endian)
- 链接器: `mips-linux-gnu-ld -EL`
- 关键宏: `-DMY_STDLIB -DARCH_MIPS -DNORMALUNIX -DLINUX`
- **未定义**: `USE_FS` (因此文件 I/O 走真实 syscall，非 in-memory FS)
- 源文件列表包含 `doomgeneric_img.o` 和 `my_stdlib.o`，**不包含** `fake_fs.o`

---

## 3. Node 环境与 vm.js

- **Node 版本**: **v18.20.4**
- **Node 路径**: `/usr/bin/node`
- **vm.js**: **不存在**。`/app/vm.js` 无此文件，`/app/` 下无任何 `.js` 文件

---

## 4. 其他环境事实

- `/app/doom.wad` 存在，大小 4,196,020 bytes (Doom IWAD 数据文件)
- `/app/doomgeneric/` 是 git 仓库 (含 `.git/` 目录)
- 可用工具: `readelf`, `objdump` (GNU Binutils 2.40), `node` v18.20.4
- 不可用工具: `file`, `hexdump`, `xxd` (objdump 无法反汇编 MIPS — 报 "can't disassemble for architecture UNKNOWN"，需依赖 readelf 的 hex dump 和源码分析)
- 二进制中 `objdump -d` 不可用，但 `readelf -x .text` 可获取原始字节用于分析

---

## 5. 未知/无法确定的项

- **MIPS 系统调用的完整运行时集合**: 源码中定义了 13 个 syscall 号，但实际运行时哪些会被触发取决于游戏执行路径。从代码分析，帧保存路径确定使用 open(2)/write(1)/close(3)；WAD 加载使用 open(2)/lseek(8)/read(0)/close(3)；stdout 输出使用 write(1)。其他 syscall (fsync/rename/mkdir/unlink/exit/time/gettimeofday/nanosleep) 在源码中有定义但具体触发路径未逐一追踪。
- **`writeBMPFile` 函数在二进制中的精确地址**: 该函数为 LOCAL 符号，在 `doomgeneric_img.o` 的 `.text` 段中 (起始 0x004395b0)，但 map 文件中未列出其独立条目 (可能被内联或符号被优化)。
- **帧保存是否受 `screenvisible` 标志影响**: `D_Display()` 仅在 `screenvisible` 为 true 时调用，而 `screenvisible` 的初始化和切换逻辑在 `d_main.c` 中，未在本轮追踪。

以下是本轮只读勘察的事实清单。

---

## 1. /app/doomgeneric_mips ELF 二进制分析

**文件确认**: `/app/doomgeneric_mips` 存在，大小 1,543,608 字节，权限 `-rwxr-xr-x`。

**ELF 头** (via `readelf -h`):
- **Class**: ELF32
- **Data (字节序)**: 2's complement, **little endian** (MIPS little-endian, 即 mipsel)
- **Type**: EXEC (可执行文件)
- **Machine**: MIPS R3000
- **ISA**: MIPS32r2
- **FP ABI**: Hard float (double precision)
- **ABI Flags**: noreorder, cpic, o32, mips32r2
- **Entry point**: **0x400110**
- **OS/ABI**: UNIX - System V
- **Compiler**: Debian clang version 14.0.6 (via `.comment` section)

**段布局** (via `readelf -l`):
| 段类型 | 文件偏移 | 虚拟地址 | 文件大小 | 内存大小 | 权限 | 对齐 |
|--------|---------|---------|---------|---------|------|------|
| ABIFLAGS | 0x0000d8 | 0x004000d8 | 0x18 | 0x18 | R | 0x8 |
| REGINFO | 0x0000f0 | 0x004000f0 | 0x18 | 0x18 | R | 0x4 |
| LOAD (text+rodata) | 0x000000 | 0x00400000 | 0x56514 | 0x56514 | R E | 0x10000 |
| LOAD (data+bss) | 0x056520 | 0x00466520 | 0x0eb80 | **0x4004b270** (~1GB) | RW | 0x10000 |
| GNU_STACK | 0x000000 | 0x00000000 | 0x00000 | 0x00000 | RW | 0x10 |

**节区布局** (via `readelf -S`):
- `.text`: 0x00400110, 大小 0x3dbd0 (~248KB), AX
- `.rodata`: 0x0043dce0, 大小 0x18834 (~99KB), A
- `.data`: 0x00466520, 大小 0x0eb80 (~60KB), WA
- `.bss`: 0x004750c0, 大小 **0x4003c6d0** (~1GB), WA — 这是 in-memory 文件系统的存储区域
- 包含完整 DWARF 调试信息 (`.debug_info`, `.debug_abbrev`, `.debug_line` 等)
- 符号表: 466 个符号

**MIPS 系统调用** (via 源码 `my_stdlib.c` + 二进制符号表):

二进制使用 **MIPS o32 ABI** 的 `syscall` 指令 (opcode 0x0000000c)。在 `.text` 段中共发现 **45 处** syscall 指令。

源码中定义并使用的系统调用号 (MIPS o32 编号):
| 系统调用 | 编号 | 用途 |
|---------|------|------|
| `SYS_read` | 0 | 读取文件 (WAD 加载) |
| `SYS_write` | 1 | 写文件 (帧保存、stdout) |
| `SYS_open` | 2 | 打开文件 (WAD 加载、帧保存) |
| `SYS_close` | 3 | 关闭文件 |
| `SYS_lseek` | 8 | 文件定位 (WAD 加载) |
| `SYS_fsync` | 74 | 文件同步 |
| `SYS_rename` | 82 | 重命名文件 |
| `SYS_mkdir` | 83 | 创建目录 |
| `SYS_unlink` | 87 | 删除文件 |
| `SYS_exit` | 60 | 进程退出 |
| `SYS_time` | 201 | 获取时间 |
| `SYS_gettimeofday` | 96 | 获取时间 |
| `SYS_nanosleep` | 35 | 睡眠 |

**关键路由逻辑** (`my_stdlib.c:1533-1564`):
- `syscall6()` 是统一的系统调用分发器
- **stdout/stderr (fd 0,1) 的 write** 直接走 `real_syscall6()` → 真实 MIPS syscall
- **其他文件操作** (read/write/open/close/lseek/fsync/rename/mkdir/unlink): 由于 `USE_FS` **未在 Makefile 中定义**，`#ifdef USE_FS` 分支不生效，所有文件 I/O 也走 `real_syscall6()` → **真实 MIPS syscall**
- 注意: `fake_fs.c` (in-memory 文件系统) **不在 Makefile 的编译列表中**，未参与链接。`.bss` 段的 ~1GB 大小来自其他数据分配 (如 Doom 游戏内存)，并非 in-memory FS
- WAD 文件加载 (`my_stdlib.c:234-270`) 使用 `real_syscall6(SYS_open, "doom.wad", O_RDONLY)` 直接从真实文件系统读取

**二进制中确认的帧相关符号**:
- `writeBMPFile` (LOCAL, 在 `doomgeneric_img.o` 中)
- `DG_DrawFrame` (GLOBAL, 地址 0x004395e4)
- `DG_Init` (GLOBAL, 地址 0x004395b0)
- `doomgeneric_Create` (GLOBAL, 地址 0x00439560)
- `doomgeneric_Tick` (地址 0x00403ef0)
- `I_FinishUpdate` (地址 0x004392d0)
- `D_Display` (地址 0x004037d8)
- 字符串 `/tmp/frame.bmp` 和 `DoomGeneric initialized. Frames will be saved to /tmp/frame.bmp` 存在于 `.rodata` 中

---

## 2. doomgeneric 源码帧渲染与帧保存逻辑

**源码目录**: `/app/doomgeneric/doomgeneric/` (git 仓库，含 `.git` 目录)

**帧渲染调用链**:
```
main() [doomgeneric_img.c:231]
  → doomgeneric_Create() [doomgeneric.c:14]
    → D_DoomMain() [d_main.c]
      → D_DoomLoop() [d_main.c:425]
        → doomgeneric_Tick() [d_main.c:459]
          → I_StartFrame() [i_video.c, 空函数]
          → TryRunTics() [d_loop.c:707]
          → S_UpdateSounds()
          → D_Display() [d_main.c:170] (if screenvisible)
            → I_FinishUpdate() [i_video.c:267]
              → cmap_to_fb() 将 320x200 Doom 屏幕缩放/转换到 640x400 帧缓冲
              → DG_DrawFrame() [i_video.c:315]
```

**帧保存逻辑** (`doomgeneric_img.c:170-181`):
```c
int drawk = 0;
void DG_DrawFrame()
{
  if (drawk++ % 10 == 0) {
    writeBMPFile("/tmp/frame.bmp", (uint32_t*)DG_ScreenBuffer, DOOMGENERIC_RESX, DOOMGENERIC_RESY);
  }
}
```
- **保存频率**: 每 10 帧保存一次 (drawk=0,10,20,30,...)
- **路径**: `/tmp/frame.bmp` (硬编码)
- **命名规则**: 固定文件名，无编号，每次覆盖

**帧文件格式** (`doomgeneric_img.c:92-161`):
- **格式**: BMP (Windows Bitmap)
- **BMP 文件头** (14 bytes):
  - Signature: `0x4D42` ('BM' little-endian)
  - File size: 1,024,054 bytes
  - Reserved: 0
  - Data offset: 54
- **DIB 头** (40 bytes):
  - Header size: 40
  - Width: 640
  - Height: -400 (负值表示 top-down 扫描)
  - Color planes: 1
  - Bits per pixel: 32
  - Compression: 0 (uncompressed)
  - Image size: 1,024,000
- **像素数据** (1,024,000 bytes): 640×400×4 = 32-bit BGRA
  - 像素布局: blue(offset 0), green(offset 8), red(offset 16), alpha(offset 24)
  - 来源: `DG_ScreenBuffer` (由 `doomgeneric_Create` 分配, `malloc(640*400*4)`)
  - 注意: 源码注释说 "Swap R and B (RGBA to BGRA)" 但实际代码只是直接复制 `buffer[y*width+x]`，未做字节交换。帧缓冲中的像素已经是 BGRA 格式 (由 `cmap_to_fb` 按 `red.offset=16, green.offset=8, blue.offset=0` 写入)

**帧文件总大小**: 54 (header) + 1,024,000 (pixels) = **1,024,054 bytes**

**帧写出方式**:
1. `fopen("/tmp/frame.bmp", "wb")` → 调用 `syscall3(SYS_open=2, path, O_WRONLY|O_CREAT|O_TRUNC, 0644)` → `real_syscall6()` → **MIPS `syscall` 指令 (open, nr=2)**
2. `fwrite(bmp, 1, file_size, file)` → 调用 `syscall3(SYS_write=1, fd, ptr, 1024054)` → `real_syscall6()` → **MIPS `syscall` 指令 (write, nr=1)**
3. `fclose(file)` → 调用 `syscall1(SYS_close=3, fd)` → `real_syscall6()` → **MIPS `syscall` 指令 (close, nr=3)**

**分辨率参数**:
- `DOOMGENERIC_RESX` = 640, `DOOMGENERIC_RESY` = 400 (定义于 `doomgeneric.h:9-14`)
- `SCREENWIDTH` = 320, `SCREENHEIGHT` = 200 (定义于 `i_video.h:28-29`)
- 帧缓冲为 640×400，Doom 内部渲染为 320×200，通过 `cmap_to_fb` 缩放 (默认 `fb_scaling=2`)

**构建配置** (Makefile):
- 编译器: clang, target `mips-unknown-linux-gnu`
- 汇编器: `mips-linux-gnu-as -march=mips32r2 -EL` (little-endian)
- 链接器: `mips-linux-gnu-ld -EL`
- 关键宏: `-DMY_STDLIB -DARCH_MIPS -DNORMALUNIX -DLINUX`
- **未定义**: `USE_FS` (因此文件 I/O 走真实 syscall，非 in-memory FS)
- 源文件列表包含 `doomgeneric_img.o` 和 `my_stdlib.o`，**不包含** `fake_fs.o`

---

## 3. Node 环境与 vm.js

- **Node 版本**: **v18.20.4**
- **Node 路径**: `/usr/bin/node`
- **vm.js**: **不存在**。`/app/vm.js` 无此文件，`/app/` 下无任何 `.js` 文件

---

## 4. 其他环境事实

- `/app/doom.wad` 存在，大小 4,196,020 bytes (Doom IWAD 数据文件)
- `/app/doomgeneric/` 是 git 仓库 (含 `.git/` 目录)
- 可用工具: `readelf`, `objdump` (GNU Binutils 2.40), `node` v18.20.4
- 不可用工具: `file`, `hexdump`, `xxd` (objdump 无法反汇编 MIPS — 报 "can't disassemble for architecture UNKNOWN"，需依赖 readelf 的 hex dump 和源码分析)
- 二进制中 `objdump -d` 不可用，但 `readelf -x .text` 可获取原始字节用于分析

---

## 5. 未知/无法确定的项

- **MIPS 系统调用的完整运行时集合**: 源码中定义了 13 个 syscall 号，但实际运行时哪些会被触发取决于游戏执行路径。从代码分析，帧保存路径确定使用 open(2)/write(1)/close(3)；WAD 加载使用 open(2)/lseek(8)/read(0)/close(3)；stdout 输出使用 write(1)。其他 syscall (fsync/rename/mkdir/unlink/exit/time/gettimeofday/nanosleep) 在源码中有定义但具体触发路径未逐一追踪。
- **`writeBMPFile` 函数在二进制中的精确地址**: 该函数为 LOCAL 符号，在 `doomgeneric_img.o` 的 `.text` 段中 (起始 0x004395b0)，但 map 文件中未列出其独立条目 (可能被内联或符号被优化)。
- **帧保存是否受 `screenvisible` 标志影响**: `D_Display()` 仅在 `screenvisible` 为 true 时调用，而 `screenvisible` 的初始化和切换逻辑在 `d_main.c` 中，未在本轮追踪。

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
