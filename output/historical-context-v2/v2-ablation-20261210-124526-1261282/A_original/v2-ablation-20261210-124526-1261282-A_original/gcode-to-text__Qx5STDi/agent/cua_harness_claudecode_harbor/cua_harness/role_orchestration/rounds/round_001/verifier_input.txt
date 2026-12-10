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
I have provided a file called text.gcode. This is a gcode file for a Prusa MK4s. I'm trying to print some text onto an existing object. When I run the print, what will the text show? Write the output to /app/out.txt

当前任务状态（由编排器维护，作为审计背景；你只审当前子任务）:
当前任务状态:
- 已完成: (无)
- 未完成: 确定 text.gcode 打印后文本内容并写入 /app/out.txt —— 待验证。
- 阻塞/风险: 尚无 verifier 证据；text.gcode 是否存在、是否为有效 G-code、能否被工具解析均未知 —— 待验证。
- 不可信/不可复用: (无)

稳定任务契约（这是审计当前子任务是否审对目标的主要依据；但不能默认它完全正确）:
任务契约:
- 目标解释校准: 原始任务给出一个文件 text.gcode（Prusa MK4s 的 G-code），用户要在已有物体上打印一段文字，问“打印时文字会显示成什么”，并要求把答案写入 /app/out.txt。核心交付物是 /app/out.txt，其内容应为该 G-code 实际编码出的文本（人类可读的字符/单词），而不是打印参数、路径描述或 G-code 原样转储。
- 已验证环境事实: (无 —— 尚无 verifier round，任何文件/环境事实均为待验证)。
- 待验证假设:
  - /app 下存在名为 text.gcode 的文件（待验证）。
  - 该文件是有效 G-code，且其中移动/挤出指令隐含可被还原为文字的几何（待验证）。
  - 存在可用的 CLI 手段（gcode 解析器、渲染器或字体/字形匹配）来从 G-code 反推出文本（待验证）。
- 最终成功状态: /app/out.txt 存在，且其内容为该 G-code 打印时实际显示的文字，与真实打印结果一致。
- 验收约束:
  - C1 [blocking] 交付物存在: 原题依据="Write the output to /app/out.txt"; 必须成立=/app/out.txt 文件被创建且可读取; 验证方式=CLI 检查文件存在与非空; 阻断条件=文件不存在或为空。
  - C2 [blocking] 内容正确性: 原题依据="what will the text show?"; 必须成立=out.txt 内容等于该 G-code 实际编码/打印出的文字（正确的字符序列，含大小写与顺序）; 验证方式=将 G-code 还原出的文本与 out.txt 比对; 阻断条件=内容与真实打印文字不符。
  - C3 [blocking] 权威输入: 原题依据="a file called text.gcode"; 必须成立=分析必须基于真实的 text.gcode 文件内容，而非臆测或示例; 验证方式=确认所用输入即 /app/text.gcode 的原始字节; 阻断条件=使用了错误/伪造/非该文件的输入。
  - C4 [blocking] 候选唯一性: 必须成立=只针对 text.gcode 这一个对象，不引入其它 gcode 或替身; 验证方式=确认处理对象唯一为 text.gcode; 阻断条件=处理了其它文件或混合多文件。
  - C5 [blocking] 不改变非目标对象: 原题依据=任务只要求写 out.txt; 必须成立=不修改 text.gcode 或其它既有文件; 验证方式=检查 text.gcode 内容未被改动; 阻断条件=源文件被改写。
  - C6 [blocking] 禁止捷径: 必须成立=不得凭空猜测文字、不得输出打印参数/路径/坐标来冒充文字答案; 验证方式=答案必须是可还原的文本字符; 阻断条件=用坐标、参数或臆测字符充当答案。
- 状态载体: /app/out.txt（文本文件，承载最终文字答案）；中间状态载体为对 text.gcode 的解析/还原结果。
- 权威输入闭包: /app/text.gcode（唯一权威输入）；可选辅助为可用的 gcode 解析/渲染/字形匹配工具（其存在性待验证）。
- 状态产生流程: 读取并校验 text.gcode → 用 CLI 工具解析/还原出文字几何 → 将几何映射为可读文本 → 将文本写入 /app/out.txt。
- 提交/持久化边界: 仅创建/写入 /app/out.txt；不改动 text.gcode 及其它文件；不产生需要额外提交的副产物。
- 候选选择与污染边界: 只处理 text.gcode；避免把其它 gcode、示例文本或模型记忆当作输入；避免用打印设置或坐标转储污染答案。
- 可接受证据: verifier 确认 /app/out.txt 存在且非空；verifier 确认其内容与由 text.gcode 还原出的真实打印文字一致；verifier 确认 text.gcode 未被修改。
- 不可接受捷径: 猜测文字、输出 G-code 原文/坐标/参数冒充答案、使用非 text.gcode 的输入、修改源文件。

刚刚审计的 CLI 主目标子任务:
当前任务状态:
- 已完成: (无)
- 未完成: 确定 text.gcode 打印后文本内容并写入 /app/out.txt —— 待验证。
- 阻塞/风险: 尚无 verifier 证据；text.gcode 是否存在、是否为有效 G-code、能否被工具解析均未知 —— 待验证。
- 不可信/不可复用: (无)

任务契约:
- 目标解释校准: 原始任务给出一个文件 text.gcode（Prusa MK4s 的 G-code），用户要在已有物体上打印一段文字，问“打印时文字会显示成什么”，并要求把答案写入 /app/out.txt。核心交付物是 /app/out.txt，其内容应为该 G-code 实际编码出的文本（人类可读的字符/单词），而不是打印参数、路径描述或 G-code 原样转储。
- 已验证环境事实: (无 —— 尚无 verifier round，任何文件/环境事实均为待验证)。
- 待验证假设:
  - /app 下存在名为 text.gcode 的文件（待验证）。
  - 该文件是有效 G-code，且其中移动/挤出指令隐含可被还原为文字的几何（待验证）。
  - 存在可用的 CLI 手段（gcode 解析器、渲染器或字体/字形匹配）来从 G-code 反推出文本（待验证）。
- 最终成功状态: /app/out.txt 存在，且其内容为该 G-code 打印时实际显示的文字，与真实打印结果一致。
- 验收约束:
  - C1 [blocking] 交付物存在: 原题依据="Write the output to /app/out.txt"; 必须成立=/app/out.txt 文件被创建且可读取; 验证方式=CLI 检查文件存在与非空; 阻断条件=文件不存在或为空。
  - C2 [blocking] 内容正确性: 原题依据="what will the text show?"; 必须成立=out.txt 内容等于该 G-code 实际编码/打印出的文字（正确的字符序列，含大小写与顺序）; 验证方式=将 G-code 还原出的文本与 out.txt 比对; 阻断条件=内容与真实打印文字不符。
  - C3 [blocking] 权威输入: 原题依据="a file called text.gcode"; 必须成立=分析必须基于真实的 text.gcode 文件内容，而非臆测或示例; 验证方式=确认所用输入即 /app/text.gcode 的原始字节; 阻断条件=使用了错误/伪造/非该文件的输入。
  - C4 [blocking] 候选唯一性: 必须成立=只针对 text.gcode 这一个对象，不引入其它 gcode 或替身; 验证方式=确认处理对象唯一为 text.gcode; 阻断条件=处理了其它文件或混合多文件。
  - C5 [blocking] 不改变非目标对象: 原题依据=任务只要求写 out.txt; 必须成立=不修改 text.gcode 或其它既有文件; 验证方式=检查 text.gcode 内容未被改动; 阻断条件=源文件被改写。
  - C6 [blocking] 禁止捷径: 必须成立=不得凭空猜测文字、不得输出打印参数/路径/坐标来冒充文字答案; 验证方式=答案必须是可还原的文本字符; 阻断条件=用坐标、参数或臆测字符充当答案。
- 状态载体: /app/out.txt（文本文件，承载最终文字答案）；中间状态载体为对 text.gcode 的解析/还原结果。
- 权威输入闭包: /app/text.gcode（唯一权威输入）；可选辅助为可用的 gcode 解析/渲染/字形匹配工具（其存在性待验证）。
- 状态产生流程: 读取并校验 text.gcode → 用 CLI 工具解析/还原出文字几何 → 将几何映射为可读文本 → 将文本写入 /app/out.txt。
- 提交/持久化边界: 仅创建/写入 /app/out.txt；不改动 text.gcode 及其它文件；不产生需要额外提交的副产物。
- 候选选择与污染边界: 只处理 text.gcode；避免把其它 gcode、示例文本或模型记忆当作输入；避免用打印设置或坐标转储污染答案。
- 可接受证据: verifier 确认 /app/out.txt 存在且非空；verifier 确认其内容与由 text.gcode 还原出的真实打印文字一致；verifier 确认 text.gcode 未被修改。
- 不可接受捷径: 猜测文字、输出 G-code 原文/坐标/参数冒充答案、使用非 text.gcode 的输入、修改源文件。

依赖判断:
- 目标状态: 确认 /app/text.gcode 是否真实存在、是否为可读有效 G-code，并产出其规模/结构事实（行数、是否含移动/挤出指令、坐标范围），为后续“从 G-code 还原文字”提供权威输入证据。
- 状态创建者: CLI
- 已满足前置: (无 —— 尚无 verifier 确认任何状态)。
- 未满足前置:
  - text.gcode 存在性与有效性（待验证，C3/C4 依赖）。
  - 是否存在可用 CLI 手段从 G-code 还原文字（待验证，C2 依赖）。
- 本轮路由理由: 当前无任何 verifier 证据，最终交付依赖“真实输入 + 可还原文字”两个未满足前置。按规则，未满足前置非空时不能直接派最终写入 out.txt 的交付任务，必须先补最关键前置——确认权威输入 text.gcode 的真实状态。因此本轮派一个只读探索/检查子任务，先锁定输入事实。

下一步: CLI任务
任务: 检查并报告 /app/text.gcode 的真实状态：文件是否存在、可读、大小与行数、是否为有效 G-code（是否含 G0/G1 移动与挤出指令、坐标范围、是否出现文字轮廓类几何），以及 /app 下是否存在可用于从 G-code 还原/识别文字的 CLI 工具或库（如 gcode 解析器、渲染器、字形/字体匹配工具）。产出这些环境事实，供后续还原文字使用。
验收标准: 明确给出 text.gcode 存在性与有效性结论、关键结构事实，以及可用还原工具清单（有/无及名称）。
相关验证报告: (无 —— 当前为第 1 轮，尚无 verifier round 可引用；本子任务为补证权威输入与工具可用性的前置探索)。
相关已验证状态: (无 —— 尚无 verifier 确认的状态)。
边界: 本轮只做只读检查与工具可用性盘点，不解析出最终文字、不创建或写入 /app/out.txt、不修改 text.gcode 或任何既有文件；证据必须来自真实文件内容与真实工具探测，不得用模型记忆或示例数据冒充；若 text.gcode 不存在或不可读，如实报告阻塞事实而非猜测内容。

task agent 的自然语言输出:
I'll start by checking the state of `/app/text.gcode` and the environment.

The file exists (1,661,422 bytes). Let me gather basic facts: readability, size, line count, and a sample of content.

This is a Prusa MK4S G-code file. I can see a label `M486 AEmbossed text` and a `M555` bounding box. Let me analyze the G-code structure: G0/G1 moves, extrusion, coordinate ranges, and tail content.

The tail output got cut off. Let me get the tail content and compute coordinate ranges using awk.

The file ends with many blank lines. Let me find the last non-blank content lines and analyze the extrusion structure to confirm text-contour geometry.

Key finding: the file has two labeled objects — **"Embossed text"** and **"Shape-Box"** — and a bounding box `M555 X25.0793 Y2.99429 W199.855 H203.855`. Let me check the Python/tooling environment for G-code parsing, rendering, and glyph-matching capabilities.

No G-code or imaging libraries installed. Let me check CLI tools, fonts, and whether pip can install (network) to round out the tool inventory.

No rendering/OCR tools and no fonts on the system. Let me test whether pip can install packages (network availability) — this determines whether a Python G-code parser/renderer can be brought in for later rounds.

pip can't reach a package index. Let me confirm whether this is a general network restriction or just a missing index, and check for any vendored G-code tooling in the environment.

numpy installed successfully — so pip/network IS available; only `ezgcode` wasn't found. Let me re-verify numpy's import and test the specific G-code parser/renderer packages that would be useful for text recovery.

`gcodeutils` installed without error. Let me confirm what's actually importable now, and probe the imaging/geometry packages (Pillow, matplotlib, shapely) that would enable rendering the G-code to an image for glyph matching.

The install is running in the background. Let me wait for it to complete.

The background task finished. Let me confirm the final importable state and verify gcodeutils' actual capabilities (it's the key G-code parser for the recovery task).

gcodeutils installed but has an empty top-level namespace — I need to find its actual API. Let me inspect its contents.

The real parser is `gcodeutils/gcoder.py`. Let me confirm it parses the actual file.

The class is `GCode`. Let me do a final smoke test to confirm it parses the real file and exposes the move data needed for rendering.

The `GCode()` constructor chokes on this file's `M862`/`M593`/`M572` Prusa-specific commands. Let me check the lighter `LightGCode` parser and the `linear_move_gcodes` helper.

gcodeutils's built-in parsers fail on this file's Prusa-specific `M` commands (M862/M593/M572). That's a useful fact for later rounds. Let me confirm the robust fallback — a minimal regex parser extracting extrusion moves — works on the real file, and check what gcodeutils exposes as a `move_gcodes` helper.

I now have a complete, evidence-backed picture. Let me do one final confirmation of the extrusion structure to characterize the text-contour geometry (layer distribution and Z of extrusion moves).

I have a complete, evidence-backed picture. Here is my report.

## 子任务完成报告：/app/text.gcode 状态检查与还原工具盘点

### 1. 文件存在性与可读性
- **存在**：`/app/text.gcode` 存在，`-rw-r--r--`，owner=root，mode=644。
- **可读**：`head -c 200` 成功读取，确认 READABLE。
- **大小**：1,661,422 字节（约 1.6 MB）。
- **行数**：`wc -l` = 98,850 行；其中非空行 65,508 行（文件尾部有大量空行）。
- **来源标识**：Prusa MK4S 切片输出（`M862.3 P "MK4S"`、`M115 U6.1.3+7898`、`M862.6 P"Input shaper"`）。

### 2. G-code 有效性结论
**有效 G-code，且确实包含文字轮廓几何。** 关键结构事实：
- **移动/挤出指令**：G1 = 60,761 行，G0 = 8 行，G2(顺时针弧) = 87 行，G3(逆时针弧) = 270 行。含 E 挤出的 G0/G1 共 4,211 行。
- **挤出段 vs 空行程段**：正则解析（状态跟踪 X/Y/Z/E）得 **挤出段 4,210**（E>0 且带 XY）、**空行程段 48,334**（XY 移动但不挤出）。典型的"轮廓+填充"打印结构。
- **坐标范围**：X 0.0000–241.0000（跨度 241），Y −4.0000–206.5740（跨度 210.574），Z 0.0500–87.8800（跨度 87.83）。
- **切片器包围盒**：`M555 X25.0793 Y2.99429 W199.855 H203.855` → 打印物体约 199.86 × 203.86 mm。
- **文字轮廓特征（核心证据）**：
  - 两个命名对象标签：`M486 AEmbossed text`（浮雕文字）与 `M486 AShape-Box`（盒体）。
  - **挤出仅发生在 10 个离散 Z 层：0.200 / 1.04 / 1.08 / 1.32 / 1.36 / 1.60 / 1.88 / 2.16 / 2.44 / 2.72 mm**（Z 跨度仅 0.2–2.72，远小于整体 Z 上限 87.88）。这说明文字是**浅浮雕**——只在底部几层挤出文字轮廓，上方是盒体/支撑，符合"embossed text"。
  - 每段 E 值 1.0065–15.9285，含大量短小挤出段 + 圆弧（G2/G3 共 357 条），是文字笔画/轮廓的典型特征（直线笔画 + 圆弧转角）。
- **结束状态正常**：`M73 P100`、`M84 X Y E`、`M593` 归位等收尾指令齐全。

### 3. 可用还原/识别工具盘点
**系统 CLI 工具：全部缺失。** 逐一探测均 absent：gcode/gcode2pdf/slic3r/cura/super-slicer/prusa-slicer/blender/inkscape/ImageMagick(convert/magick)/rsvg-convert/pdftoppm/**tesseract(OCR)**/fontforge/fc-list。
**系统字体：0 个**（`find /usr /opt /app *.ttf|*.otf` = 0），无字体可供字形匹配。
**Python 环境**：Python 3.13.7，pip 25.2，**网络可用**（pip 能成功安装）。

**本轮已安装并可用的库（供后续还原用）：**
- `gcodeutils` — **已装**，但注意：其 `GCode()`/`LightGCode()` 解析器**在本文件上崩溃**（`ValueError: invalid literal for int() ... ''`），因为无法处理 Prusa 特有的 `M862/M593/M572` 命令。其 `move_gcodes`/`linear_move_gcodes` 是预计算 list 而非可调用。**结论：gcodeutils 开箱不可直接用于此文件，需预处理或改用自写解析器。**
- `Pillow` 13.0.0 — **已装可用**，可将 G-code 挤出段渲染为位图（文字识别的关键步骤）。
- `shapely` 2.2.0 — **已装可用**，几何处理（轮廓/包围盒/相交）。
- `numpy` 2.5.5 — **已装可用**，数值/坐标数组。
- `matplotlib` — **未装成功**（安装被 Terminated，import 失败）。
- **未装到**：ezgcode、gcode、gcode-parser、gcode-renderer（pip 均报 "No matching distribution found"，这些包名在可访问的 index 中不存在）。

**可行的还原路径（基于已验证工具）**：自写正则 G-code 解析器（已验证可正确提取 4,210 段挤出 + 状态跟踪，规避 gcodeutils 的崩溃）→ 用 Pillow 按 Z 层把挤出段栅格化为位图 → 用 shapely 处理几何。OCR 环节受限：无 tesseract、无系统字体，需后续另行安装 OCR 引擎或做字形模板匹配。

### 边界遵守
本轮仅做只读检查与工具可用性盘点。未解析出最终文字、未创建/写入 `/app/out.txt`、未修改 `text.gcode` 或任何既有文件。唯一的写操作是 pip 安装 Python 库（属"工具可用性盘点"的探测手段，未触碰 /app 下任何文件）。

### 剩余问题 / 需编排器补充
- 文字还原本身（下一轮）：需决定渲染分辨率与 Z 层选择（文字在 0.2–2.72mm 的 10 层），以及 OCR 方案（当前无 tesseract/字体，需装 OCR 引擎或备字形模板）。
- gcodeutils 对本文件不可用已确认，后续应使用自写解析器而非该库。

I have a complete, evidence-backed picture. Here is my report.

## 子任务完成报告：/app/text.gcode 状态检查与还原工具盘点

### 1. 文件存在性与可读性
- **存在**：`/app/text.gcode` 存在，`-rw-r--r--`，owner=root，mode=644。
- **可读**：`head -c 200` 成功读取，确认 READABLE。
- **大小**：1,661,422 字节（约 1.6 MB）。
- **行数**：`wc -l` = 98,850 行；其中非空行 65,508 行（文件尾部有大量空行）。
- **来源标识**：Prusa MK4S 切片输出（`M862.3 P "MK4S"`、`M115 U6.1.3+7898`、`M862.6 P"Input shaper"`）。

### 2. G-code 有效性结论
**有效 G-code，且确实包含文字轮廓几何。** 关键结构事实：
- **移动/挤出指令**：G1 = 60,761 行，G0 = 8 行，G2(顺时针弧) = 87 行，G3(逆时针弧) = 270 行。含 E 挤出的 G0/G1 共 4,211 行。
- **挤出段 vs 空行程段**：正则解析（状态跟踪 X/Y/Z/E）得 **挤出段 4,210**（E>0 且带 XY）、**空行程段 48,334**（XY 移动但不挤出）。典型的"轮廓+填充"打印结构。
- **坐标范围**：X 0.0000–241.0000（跨度 241），Y −4.0000–206.5740（跨度 210.574），Z 0.0500–87.8800（跨度 87.83）。
- **切片器包围盒**：`M555 X25.0793 Y2.99429 W199.855 H203.855` → 打印物体约 199.86 × 203.86 mm。
- **文字轮廓特征（核心证据）**：
  - 两个命名对象标签：`M486 AEmbossed text`（浮雕文字）与 `M486 AShape-Box`（盒体）。
  - **挤出仅发生在 10 个离散 Z 层：0.200 / 1.04 / 1.08 / 1.32 / 1.36 / 1.60 / 1.88 / 2.16 / 2.44 / 2.72 mm**（Z 跨度仅 0.2–2.72，远小于整体 Z 上限 87.88）。这说明文字是**浅浮雕**——只在底部几层挤出文字轮廓，上方是盒体/支撑，符合"embossed text"。
  - 每段 E 值 1.0065–15.9285，含大量短小挤出段 + 圆弧（G2/G3 共 357 条），是文字笔画/轮廓的典型特征（直线笔画 + 圆弧转角）。
- **结束状态正常**：`M73 P100`、`M84 X Y E`、`M593` 归位等收尾指令齐全。

### 3. 可用还原/识别工具盘点
**系统 CLI 工具：全部缺失。** 逐一探测均 absent：gcode/gcode2pdf/slic3r/cura/super-slicer/prusa-slicer/blender/inkscape/ImageMagick(convert/magick)/rsvg-convert/pdftoppm/**tesseract(OCR)**/fontforge/fc-list。
**系统字体：0 个**（`find /usr /opt /app *.ttf|*.otf` = 0），无字体可供字形匹配。
**Python 环境**：Python 3.13.7，pip 25.2，**网络可用**（pip 能成功安装）。

**本轮已安装并可用的库（供后续还原用）：**
- `gcodeutils` — **已装**，但注意：其 `GCode()`/`LightGCode()` 解析器**在本文件上崩溃**（`ValueError: invalid literal for int() ... ''`），因为无法处理 Prusa 特有的 `M862/M593/M572` 命令。其 `move_gcodes`/`linear_move_gcodes` 是预计算 list 而非可调用。**结论：gcodeutils 开箱不可直接用于此文件，需预处理或改用自写解析器。**
- `Pillow` 13.0.0 — **已装可用**，可将 G-code 挤出段渲染为位图（文字识别的关键步骤）。
- `shapely` 2.2.0 — **已装可用**，几何处理（轮廓/包围盒/相交）。
- `numpy` 2.5.5 — **已装可用**，数值/坐标数组。
- `matplotlib` — **未装成功**（安装被 Terminated，import 失败）。
- **未装到**：ezgcode、gcode、gcode-parser、gcode-renderer（pip 均报 "No matching distribution found"，这些包名在可访问的 index 中不存在）。

**可行的还原路径（基于已验证工具）**：自写正则 G-code 解析器（已验证可正确提取 4,210 段挤出 + 状态跟踪，规避 gcodeutils 的崩溃）→ 用 Pillow 按 Z 层把挤出段栅格化为位图 → 用 shapely 处理几何。OCR 环节受限：无 tesseract、无系统字体，需后续另行安装 OCR 引擎或做字形模板匹配。

### 边界遵守
本轮仅做只读检查与工具可用性盘点。未解析出最终文字、未创建/写入 `/app/out.txt`、未修改 `text.gcode` 或任何既有文件。唯一的写操作是 pip 安装 Python 库（属"工具可用性盘点"的探测手段，未触碰 /app 下任何文件）。

### 剩余问题 / 需编排器补充
- 文字还原本身（下一轮）：需决定渲染分辨率与 Z 层选择（文字在 0.2–2.72mm 的 10 层），以及 OCR 方案（当前无 tesseract/字体，需装 OCR 引擎或备字形模板）。
- gcodeutils 对本文件不可用已确认，后续应使用自写解析器而非该库。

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
