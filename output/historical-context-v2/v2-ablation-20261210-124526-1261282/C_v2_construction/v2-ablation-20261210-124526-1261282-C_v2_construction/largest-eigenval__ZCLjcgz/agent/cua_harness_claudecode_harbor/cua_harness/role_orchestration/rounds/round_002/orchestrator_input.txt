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
Complete the implementation in find_dominant_eigenvalue_and_eigenvector in /app/eigen.py.
"Dominant" means the eigenvalue with the largest magnitude.
The input is a 2D square numpy array with real np.float64 entries, up to size 10x10, and it is not necessarily symmetric so the eigen pair may be complex.
Optimize the function such that it consistently runs faster than the reference numpy solution in /app/eval.py, while satisfying np.allclose(A @ eigenvec, eigenval * eigenvec).
We will run multiple tests and take the median time per call.
You may install system-wide python packages or even use other languages, but the entrypoint must be a Python function in /app/eigen.py.
`/app/eval.py` can help you iterate.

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
- 目标解释校准: 在 /app/eigen.py 中实现 find_dominant_eigenvalue_and_eigenvector，输入为至多 10x10 的实数 np.float64 二维方阵（不一定对称，特征对可能为复数）；“dominant”定义为模长最大的特征值；函数须返回该特征值 eigenval 与对应特征向量 eigenvec，满足 np.allclose(A @ eigenvec, eigenval * eigenvec)；且须在 /app/eval.py 的多次测试取 median per call 计时下稳定快于参考 numpy 方案。入口必须是 /app/eigen.py 中的 Python 函数，可安装系统级包或借助其它语言实现，但入口形态不变。
- 已验证环境事实: 无（第一轮，尚无 verifier round 或真实环境证据）。
- 待验证假设: /app/eigen.py 与 /app/eval.py 均存在；eval.py 定义了参考 numpy 方案、计时与测试输入生成；当前 eigen.py 函数为待补全的桩；环境可安装/编译扩展。
- 最终成功状态: /app/eigen.py 中该函数已实现，对 eval.py 的测试矩阵返回模长最大的特征值与满足 allclose 的特征向量，且 median per call 稳定快于参考 numpy 方案。
- 验收约束:
  - C1 [blocking] 入口与文件: 原题依据="entrypoint must be a Python function in /app/eigen.py"; 必须成立=被测函数为 /app/eigen.py 中的 Python 函数、签名与 eval.py 调用方式一致; 验证方式=CLI 读取 /app/eigen.py 与 /app/eval.py 并实际调用; 阻断条件=入口不在该文件/函数、或签名不匹配导致 eval 无法调用。
  - C2 [blocking] 正确性: 原题依据="satisfying np.allclose(A @ eigenvec, eigenval * eigenvec)"; 必须成立=对 eval.py 的每个测试矩阵该等式成立; 验证方式=CLI 运行 eval 或独立脚本逐矩阵断言 allclose; 阻断条件=任一测试矩阵 allclose 失败。
  - C3 [blocking] dominant 语义: 原题依据="eigenvalue with the largest magnitude"; 必须成立=返回的特征值是模长最大者（含复数情形按 |λ| 比较）; 验证方式=CLI 与 np.linalg.eig 的模长排序对照; 阻断条件=返回非最大模长特征值。
  - C4 [blocking] 性能: 原题依据="consistently runs faster than the reference numpy solution in /app/eval.py ... take the median time per call"; 必须成立=多次测试 median per call 稳定低于参考方案; 验证方式=CLI 运行 /app/eval.py 的计时并比较 median; 阻断条件=median 不严格快于参考（含持平或更慢）。
  - C5 [blocking] 输入域: 原题依据="2D square numpy array with real np.float64 entries, up to size 10x10, not necessarily symmetric ... may be complex"; 必须成立=正确处理至多 10x10 实数方阵、非对称、复特征对; 验证方式=CLI 用非对称/复特征矩阵测试; 阻断条件=对非对称或复特征输入出错或结果错误。
  - C6 [blocking] 权威输入与不可改对象: 原题依据="reference numpy solution in /app/eval.py ... /app/eval.py can help you iterate"; 必须成立=以 /app/eval.py 的参考方案、计时与测试输入为权威基准，不得修改 eval.py 以放宽比较或计时; 验证方式=CLI 确认 eval.py 未被改动、比较逻辑来自 eval.py; 阻断条件=修改 eval.py 的参考实现/计时/测试输入来“赢”。
  - C7 [blocking] 不可接受捷径: 原题依据=正确性+性能双约束; 必须成立=不得硬编码/缓存特定测试矩阵答案、不得返回平凡向量、不得绕过真实特征计算; 验证方式=CLI 用 eval 之外的新矩阵抽查正确性; 阻断条件=新矩阵上结果错误或依赖特定输入。
- 状态载体: /app/eigen.py 中 find_dominant_eigenvalue_and_eigenvector 的实现（及其依赖的已安装包/扩展）；性能与正确性由 /app/eval.py 的运行时结果承载。
- 权威输入闭包: /app/eval.py（参考方案、计时、测试输入生成）与 /app/eigen.py（被测入口）；输入矩阵为至多 10x10 实数 np.float64 方阵。
- 状态产生流程: 先读取/运行 eval.py 与 eigen.py 校准接口与基准 → 实现 eigen.py 函数 → 用 eval.py 计时比较 median 并逐矩阵校验 allclose 与 dominant 语义 → 迭代优化直至稳定更快且全对。
- 提交/持久化边界: 只持久化 /app/eigen.py（及为支持它而安装的系统级包/编译产物）；不得改动 /app/eval.py 的比较、计时或测试输入；不得改动其它无关文件。
- 候选选择与污染边界: 每轮只推进一个主状态变化；性能优化不得以牺牲正确性/allclose 为代价；不得用特定测试矩阵的答案污染通用实现。
- 可接受证据: CLI 实际运行 /app/eval.py 得到的 median 计时对比、逐矩阵 allclose 断言结果、以及 /app/eigen.py 与 /app/eval.py 的源码读取结果。
- 不可接受捷径: 修改 eval.py 基准/计时/输入、硬编码或缓存特定矩阵答案、返回平凡/伪造特征对、仅凭 task agent 自述而不以 CLI 运行结果为准。

上一轮当前任务状态:
当前任务状态:
- 原始任务要求完成 /app/eigen.py 中 find_dominant_eigenvalue_and_eigenvector 的实现，并使其在 /app/eval.py 的基准下稳定快于参考 numpy 方案，同时满足 np.allclose(A @ eigenvec, eigenval * eigenvec)。
- 待验证: /app/eigen.py 是否存在、当前函数签名与桩实现形态、返回结构（eigenval/eigenvec 顺序与 dtype 约定）。
- 待验证: /app/eval.py 是否存在、其参考 numpy 方案如何调用被测函数、计时方式（median per call）、测试矩阵规模与输入生成方式。
- 待验证: 运行环境 Python/numpy 版本、是否允许并方便安装系统级包、是否可引入其它语言扩展。
- 待验证: 当前实现是否已能跑通、正确性是否成立、相对参考方案的性能差距。
- 已完成: 无（尚无 verifier 证据）。
- 阻塞/风险: 无（尚未发现，待环境检查确认）。
- 不可信/不可复用: 无。

历史 verifier 报告原文（按 round 编号；这是可信中间状态的权威来源）:
--- Round 1 verifier report ---
round_id: round_001
对应子任务:
当前任务状态:
- 原始任务要求完成 /app/eigen.py 中 find_dominant_eigenvalue_and_eigenvector 的实现，并使其在 /app/eval.py 的基准下稳定快于参考 numpy 方案，同时满足 np.allclose(A @ eigenvec, eigenval * eigenvec)。
- 待验证: /app/eigen.py 是否存在、当前函数签名与桩实现形态、返回结构（eigenval/eigenvec 顺序与 dtype 约定）。
- 待验证: /app/eval.py 是否存在、其参考 numpy 方案如何调用被测函数、计时方式（median per call）、测试矩阵规模与输入生成方式。
- 待验证: 运行环境 Python/numpy 版本、是否允许并方便安装系统级包、是否可引入其它语言扩展。
- 待验证: 当前实现是否已能跑通、正确性是否成立、相对参考方案的性能差距。
- 已完成: 无（尚无 verifier 证据）。
- 阻塞/风险: 无（尚未发现，待环境检查确认）。
- 不可信/不可复用: 无。

任务契约:
- 目标解释校准: 在 /app/eigen.py 中实现 find_dominant_eigenvalue_and_eigenvector，输入为至多 10x10 的实数 np.float64 二维方阵（不一定对称，特征对可能为复数）；“dominant”定义为模长最大的特征值；函数须返回该特征值 eigenval 与对应特征向量 eigenvec，满足 np.allclose(A @ eigenvec, eigenval * eigenvec)；且须在 /app/eval.py 的多次测试取 median per call 计时下稳定快于参考 numpy 方案。入口必须是 /app/eigen.py 中的 Python 函数，可安装系统级包或借助其它语言实现，但入口形态不变。
- 已验证环境事实: 无（第一轮，尚无 verifier round 或真实环境证据）。
- 待验证假设: /app/eigen.py 与 /app/eval.py 均存在；eval.py 定义了参考 numpy 方案、计时与测试输入生成；当前 eigen.py 函数为待补全的桩；环境可安装/编译扩展。
- 最终成功状态: /app/eigen.py 中该函数已实现，对 eval.py 的

...[truncated 2586 chars; kept head and tail]...

改或交付任务。

下一步: CLI任务
任务: 通过 CLI 读取 /app/eigen.py 与 /app/eval.py 的完整内容并做非交互式诊断，产出：(1) find_dominant_eigenvalue_and_eigenvector 的当前签名、返回结构（eigenval/eigenvec 的顺序与 dtype 约定）与桩实现现状；(2) eval.py 中参考 numpy 方案的实现、如何调用被测函数、median per call 的计时方式与测试输入生成逻辑（规模、是否含非对称/复特征矩阵）；(3) 运行环境 Python/numpy 版本，以及当前实现能否被 eval.py 成功调用（如可，记录一次运行的正确性/计时输出）。
验收标准: 能明确回答上述接口、基准、输入生成与环境版本；若运行 eval.py，给出一次真实运行的输出摘要。
相关验证报告: 无（第一轮，尚无 verifier round 可引用）。
相关已验证状态: 无（均为待验证）。
边界: 本轮只做读取与诊断，不修改 /app/eigen.py 或 /app/eval.py，不安装/编译任何包，不实现或优化算法；证据必须来自 CLI 实际读取与运行，不得凭推测；不得改动 eval.py 的任何比较/计时/输入逻辑。
verifier 报告原文:
状态: complete
完整性: clean
契约审计: needs_revision

## 验收约束反查

**原题约束清单**（从原始任务独立拆出，影响最终验收/评分）:
1. 状态载体/入口: 被测函数必须是 `/app/eigen.py` 中的 Python 函数 `find_dominant_eigenvalue_and_eigenvector`。
2. 权威输入: `/app/eval.py` 的参考方案、median per call 计时、测试输入生成为权威基准。
3. 正确性: 对每个测试矩阵满足 `np.allclose(A @ eigenvec, eigenval * eigenvec)`。
4. dominant 语义: 返回模长 `|λ|` 最大的特征值（含复数按模长比较）。
5. 性能: 多次测试取 median per call，**稳定快于**参考 numpy 方案。
6. 输入域: 至多 10x10 实数 `np.float64` 方阵，非对称，特征对可能为复数。
7. 持久化边界: 只持久化 `/app/eigen.py`（及支持它的已安装包/编译产物）；不得改动 `/app/eval.py` 的比较/计时/输入。
8. 禁止捷径: 不得硬编码/缓存特定矩阵答案、不得返回平凡/伪造特征对、不得绕过真实特征计算。

**契约覆盖检查**: 契约 C1–C7 对上述 8 项覆盖完整，无遗漏、无弱化、无写歪、无互相矛盾。C1↔1、C2↔3、C3↔4、C4↔5、C5↔6、C6↔2/7、C7↔8。

**逐项反查**（独立证据均来自本轮 CLI 只读检查 + 实跑，非 task agent 自述）:
- C1 入口与文件 — 原题依据="entrypoint must be a Python function in /app/eigen.py"；blocking；证据=读 `/app/eigen.py:4` 得 `def find_dominant_eigenvalue_and_eigenvector(A: np.ndarray)`，单参数、无返回注解；`/app/eval.py:6` `from eigen import ...`；两次 `python3 eval.py` 均 EXIT=0；结论=**verified**。
- C2 正确性 — 原题依据="satisfying np.allclose(...)"；blocking；证据=`eval.py:31` 逐尺寸断言（5 尺寸全过，EXIT=0）；我另用 seed 0–4 独立复算，relres 3.4e-15~7.0e-15，`|λ|` 与 `max|eig|` 完全一致；结论=**verified**。
- C3 dominant 语义 — 原题依据="eigenvalue with the largest magnitude"；blocking；证据=独立复算 5 个新矩阵 `dominant_ok=True`（`abs(ev2)==max|eigvals|`）；结论=**verified**。
- C4 性能 — 原题依据="consistently runs faster than the reference"；blocking；证据=两次实跑 median 对比，当前实现与参考**持平/略慢**（如 run1 10x10 0.000060 vs 0.000056；run2 2x2 0.000033 vs 0.000026、10x10 0.000055 vs 0.000055）；且被测函数与 `ref_solution` 在相同 A 上 `np.allclose` 完全一致（算法逐行相同，`eigen.py:17-19` ≡ `eval.py:14-16`）；**当前实现不满足"严格快于"**；结论=**violated**（作为最终验收约束；但注意它不属于本轮子任务范围）。
- C5 输入域 — 原题依据="up to 10x10 real float64, not necessarily symmetric, may be compl

...[verifier report truncated 2842 chars; kept head and tail]...

3 2025、非 git、本轮无写）。
2. 被测函数当前是 `eval.py` 中 `ref_solution` 的**逐行拷贝**（`np.linalg.eig` + `argmax(abs)`），返回顺序 `(eigenval, eigenvec)`，各尺寸 dtype 为 complex128。
3. 正确性（C2）与 dominant 语义（C3）对 eval 的 5 个尺寸及我独立生成的 5 个新矩阵**全部成立**（relres~1e-15，`|λ|` 等于最大模特征值）。
4. 性能（C4）**当前不满足**：两次 median 计时显示被测与参考持平或略慢，因算法完全相同。`eval.py` 的 `__main__` 只打印 median、**无"必须更快"断言**，故当前实现能 EXIT=0 通过 eval.py，但**未真正 beat reference**。

缺口/不可信产物：无不可信产物。唯一未满足的 blocking 约束是 **C4（性能严格快于参考）**，它不属于本轮诊断范围，而是**下一轮实现子任务的必然核心目标**。

下一步建议：派一个实现类 CLI 子任务，在**只改 `/app/eigen.py`**、保持返回顺序 `(eigenval, eigenvec)` 与 dominant 语义、不碰 `/app/eval.py` 的前提下，实现真正加速的算法（候选：幂迭代/QR 迭代/特征多项式求根等，针对 ≤10x10 实方阵），并以 `eval.py` 的 median per call 反复验证**严格快于**参考且 C2/C3 全过。同时按上文"建议契约修订"回填环境事实、将 C4 标记为当前唯一未满足的 blocking 约束。

harness 编排反馈（不是 verifier 审计；只用于修正输出格式或完成请求）:
(没有 harness 编排反馈。)

现在是编排第 2 轮。请只输出下一步编排结果。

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
