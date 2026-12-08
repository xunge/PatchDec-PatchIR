# 架构与语义边界

## 数据流

```text
before.ll / after.ll
        ↓
LLVM 18：解析、原始指令捕获、合法性验证
        ↓
SROA + mem2reg → 表达式规范化 → CFG 清理 → 规范命名
        ↓
有效 LLVM 文本 PIR + 分析 JSON
        ↓
Python：跨版本参数 / 基本块 / SSA 对齐
        ↓
LLVM 对象 API：重命名、块布局、PHI 对排序与再次验证
        ↓
完整模块 Diff / 函数完整视图 / 有损模型视图
```

变换顺序固定。`--raw` 跳过 SSA 提升、常量/恒等式化简和 CFG cleanup，仍执行规范命名与操作数/分支方向规范化。模块文件名和调试信息移除，非调试语义信息保留在完整 PIR。

## 模块职责

| 文件 | 职责 |
| --- | --- |
| `cpp/Pass.cpp` | 插件注册、固定流水线、分析失效及 LLVM 验证 |
| `cpp/Canonical.cpp` | 保守表达式化简、命名、打印、跨版本名称与块布局应用 |
| `cpp/SourceCFG.cpp` | 提前返回分发、空转发块与无用纯计算清理 |
| `cpp/Analysis.cpp` | CFG、支配/后支配、循环、MemorySSA、模型字段和来源记录 |
| `patchir/toolchain.py` | 子进程、超时、LLVM 版本检查、规范化和验证 |
| `patchir/artifacts.py` | JSON 暂存、发布预检及失败回滚 |
| `patchir/comparison.py` | 全模块规范化、对齐、Diff 与运行记录 |
| `patchir/function_diff.py` | 主函数选择、展示模式和审计输出 |
| `patchir/batch.py` | manifest 验证、逐例执行和汇总 |
| `patchir/align.py` | 参数角色、结构/邻域及 SSA 依赖匹配、块布局 |
| `patchir/presentation.py` | 完整函数视图与默认有损模型视图 |
| `patchir/metrics.py` | 增删行数和标签指标 |
| `patchir/driver.py` | 正常 Python API 的兼容导出层 |

对齐是单射的名称对应提示，不是等价证明。名称匹配使用类型、指令形状、参数用途、有限深度 SSA 依赖、CFG 邻居和 PHI 边；唯一调用点可作为局部锚点。未匹配名称使用 `new_`，不保证对应新增源码变量。

匹配形状不以元数据附件有无作为身份；padding-only 字段插入/删除可使用 DataLayout 字节地址提示。跨块 load 使用唯一地址/用途/内存上下文；参数角色集合辅助处理使用次数变化。完整 IR 保留所有契约和实际参数。规则与审计边界见 [匹配质量](alignment-quality.md)。

布局仅改变基本块输出顺序，保留入口、所有 CFG 边和块内指令顺序。PHI 的值/前驱作为完整配对排序。对齐依据保存在 `alignment.json`。

同一名称映射生成 names-only 与结构布局两个合法候选，逐函数比较标准模型行数后选择；不按最短文本更换名称对应。`alignment.json.quality` 记录候选代价、退化、未匹配比例和未知全局内容。模型无法表达的合法 LLVM 函数保留结构布局，不阻止完整 IR 或 lossless 流程。

## 产物

`compare` 生成：

- `before.pir`、`after.pir`、`after.unaligned.pir`：完整 LLVM 模块，其中 after 已应用对齐。
- 对应 `.pir.json`：结构、内存信息和来源记录。after 的直接输入是未对齐 PIR，原始后版本来源需结合 `after.unaligned.pir.json` 与映射追溯。
- `patch.diff`、`llvm.diff`、`unaligned.diff`：完整上下文标准统一 Diff。
- `before.functions.txt`、`after.functions.txt`、`functions.diff`：函数体浏览视图，不是完整可执行模块。
- `alignment.json`：名称映射、匹配依据和块布局。
- `metrics.json`、`diagnostics.json`：稳定计数、运行耗时和诊断。
- `run.json`：输入/插件哈希、LLVM 版本、raw 与投影模式信息。

`function-diff` 默认只写指定 Diff 文件。`--audit-dir` 额外保留逐字节原始输入、完整 PIR、分析与对齐 JSON、全模块标准 Diff、`run.json` 和 `model-policy.json`。`function-diff` 的模型及 lossless 输出均省略标准头部。

产物先写临时目录并验证，再预检目标、逐个替换；捕获发布异常时回滚已替换文件。它不提供并发读者事务或崩溃持久性保证。输入不能位于比较输出目录内；审计目录不能包含输入或函数 Diff。失败以返回码为准，旧产物不代表新运行成功。

## 模型视图

模型视图用于阅读及训练，是有意有损的非可执行表示。`--lossless` 保留原生函数指令表示，但函数切片仍可能依赖模块类型、全局变量和属性定义，因此完整语义审计应使用 PIR 和原始模块。

默认投影行为：

- 移除指令附加元数据、普通 align、noundef、tail 提示和属性组引用。
- 保留位宽、整数算术标记、volatile、atomic、同步语义、原子 align、musttail/notail、调用和实际操作数。
- 结构类型使用布局表示，不依赖源结构体名；常量 GEP 使用 `addr(base, byte_offset)`，偏移来自 LLVM DataLayout，非默认地址空间和索引宽度显式保留。
- 紧邻且单次使用的常量 GEP 与 load 合并展示；不把动态地址、共享 GEP、volatile 或原子读取随意折叠。
- 合格的 private/internal、constant、unnamed_addr 字节常量直接展示为 `const.bytes(c"…")`，保留转义及终止字节；可变或地址有意义的全局仍用符号。
- 直接 `__assert_fail` 的合格文件名参数统一为 `<source-file>`；保留条件、行号、函数签名和调用。动态文件名、非零地址空间和同一常量多参数复用不处理。

属性/元数据可能承载真实契约，断言文件名也影响诊断输出；仅这些内容变化时模型 Diff 可能为空。字节偏移抽象不保留所有中间 GEP inbounds 约束。完整 PIR 和原始输入保留这些信息。

## 正确性与指标边界

LLVM verifier 只检查 IR 合法性。SROA/mem2reg 信任 LLVM 对已定义行为的变换，可能精化 undef/poison；来源记录不伪造被优化删除指令的一一对应。有限执行测试只覆盖受控输入。

整数 flags、可能立即 UB 的除法/取余、调用及内存副作用不能为了缩短 Diff 而删除。phi/select、浮点重关联、循环重构、向量化逆变换等不做无证明统一。未集成 SMT/Alive2。

同编译器同优化级别是当前目标；已经被优化器擦除的信息无法恢复，例如整个函数已变为常量返回。跨优化级别/编译器归一化和通用二进制 IR 前端不属于本项目保证。

Diff 规模是增删行总数，不包含完整上下文。无关差异减少率仅对人工或独立 oracle 标注的 equivalent 样本计算；different 是否有 Diff 不是语义保留率。没有语义 oracle 时 semantic_preservation_rate 为 null。不可规范化统计只覆盖已检测的保守场景。

## 原生 opt 接口

```sh
PATCHIR_OUTPUT=before.pir PATCHIR_ANALYSIS=before.pir.json \
  opt -load-pass-plugin ./build/PatchIR.so -passes=patchir -disable-output before.ll
opt -passes=verify -disable-output before.pir
```

`patchir-raw` 对应 raw 模式；`patchir-emit` 用于只提取打印与分析；`patchir-rename` 是内部对齐接口，通过 `PATCHIR_RENAME` 读取名称和布局 JSON。不再注册单独的 SSA/表达式/CFG/命名实验 pass。
