# 匹配、布局质量与诊断投影

这些改进作用于跨版本对应和浏览展示。名称对应不是等价证明；LLVM verifier 只验证完整 IR 的合法性。调用、读写、控制流、PHI 边、算术标记和元数据不会因匹配提示而被删除。

## 匹配规则

- **元数据附件**：使用 LLVM 导出的无附件指令副本生成匹配形状，避免 `!tbaa` 等附件有无导致连续改名；完整 IR 保留附件和属性。原生指令形状、SSA 依赖和用途仍参与匹配。
- **结构体 padding**：LLVM 导出每个已识别结构体的大小、对齐以及字段的 offset/type/size。仅当两个同名结构体大小和对齐相同、旧字段三元组按顺序完整包含于新布局（或反向包含）、且无重复歧义时，对相关常量 GEP 使用字节地址特征。保留地址空间、索引位宽、inbounds、结果元素类型及基址依赖。不对动态 GEP、真实字段迁移或未知布局作此替换。
- **跨块 load**：在局部形状回退前，要求地址操作数已有明确对应关系，再使用唯一的有限深度地址依赖、用途、循环层级、可达性及内存 clobber 特征匹配。有限深度表达式可能截断不同的地址来源，因此用途相似不能覆盖已知的指针对应；局部上下文匹配也遵守这一限制。块拆分可以改变后继数量。匹配只分配名称，不移动 load，也不推断两次读取返回相同值。
- **参数角色**：先匹配含次数的用途，再匹配双方唯一的非空用途集合，以适应内联/展开后的使用次数变化。未使用参数或同角色歧义参数不被强行匹配；ABI 参数位置不变。
- **断言**：有常量内容时保留原有的条件内容锚点；缺少 initializer 的外部条件符号还需要函数签名符号和 CFG 边支持。所有实际条件、行号和签名仍输出。外部符号文本只提供候选提示，绝不代表内容相等。

上述地址约束适用于跨块 load 和局部上下文候选。已有的局部形状、序列及 opcode 回退仍允许为编辑后的读取建立对应，因此最终名称映射不是严格的地址身份关系；同时重排重复读取并改变用途时，仍可能产生额外命名差异。

## 布局候选和指标

`compare` 先生成一份名称映射，再生成两个完整且经 LLVM 验证的候选：

1. `after.names.pir`：应用名称映射，保持规范化 after 的基本块顺序。
2. `after.layout.pir`：应用相同名称映射，尝试按 before 对应块顺序排布。

两者都按完整 PHI 的值/前驱配对排序，保持入口、块内指令顺序及所有 CFG 边。逐函数使用 GNU diff 的模型增删行数选择较短者；平局保留结构布局。多函数模块允许各函数选择不同候选，最终写入 `after.pir` 并重新验证。未对齐视图只用于审计，不因其文本更短而丢弃匹配证据。

`alignment.json.quality[function]` 包括：

| 字段 | 含义 |
|---|---|
| `model_changed_lines` | `unaligned`、`names_only`、`aligned`、`selected` 四种行数 |
| `selected_layout` / `selection_reason` | 所选布局与理由 |
| `regressed` | 最终模型是否比未对齐模型更长；不是语义错误判断 |
| `model_cost_available` / `model_cost_error` | 模型是否可表达该函数；不可用时行数和 regressed 为 null，保留结构布局 |
| `unmatched_instructions` / `named_instructions` | 未对应的命名 SSA 结果数及其总数，不含 void 指令 |
| `unmatched_regions` / `regions` | 未对应块数及总数；另有对应比例字段 |
| `moved_regions` | 选中结构布局时，相对 names-only 顺序发生位置变化的块数 |
| `evidence_reasons` | 匹配依据的计数；不包装成概率置信度 |
| `padding_layouts` | 使用 padding 地址提示的结构体 |
| `matched_address_changes` | 已对应 GEP 中实际 offset/地址空间/索引位宽变化，保留前后地址 |
| `unresolved_globals` | 前后函数引用、但缺 initializer 的全局符号；递归覆盖常量表达式与常量聚合 |

同输入也输出质量字段。模型名称冲突等展示限制不会阻止 `compare` 或 `function-diff --lossless`；默认模型模式仍明确报错。模块 `metrics.json.model_alignment` 汇总**双方共有函数**的可用模型指标，并单独报告不可用函数数量。新增/删除函数仍由完整模块 diff 表达。

`function-diff` 的 JSON 返回值和 `run.json` 包含所选函数的 `alignment_quality`。其候选行数始终采用标准模型视图，与可选诊断投影分开；`model_changed_lines` 顶层字段是用户本次实际选择视图的最终行数。

## 可选诊断投影

`--diagnostic-lines` 仅内置标准 `void __assert_fail(ptr, ptr, i32, ptr)` 的第 2 个参数（从 0 开始）。动态行号保留。`--diagnostic-policy FILE` 可独立使用，也可与内置规则组合：

```json
{
  "rules": [
    {"callee": "expat_free", "argument": 2, "type": "i32", "arity": 3}
  ]
}
```

策略必须只包含 `rules` 数组；每条规则必须具有这四个字段。`callee` 是不带 `@` 的直接函数名；`argument`、`arity` 必须为整数且 `0 <= argument < arity`；`type` 为 LLVM 整数类型。函数名、参数数量、操作数类型和常量值同时匹配才替换成 `<diagnostic-line>`；支持 LLVM 打印的 `i1 true/false`。间接调用、动态操作数、不同类型/参数数量、未登记调用不处理。自定义策略可能隐藏业务参数，调用者应只登记已确认的诊断用途。

没有通用的 `fprintf` 尾参数规则，不能把任意整数解释为行号。示例 Expat 策略只登记已分析的 `expat_free` 参数；完整 PIR 中该值仍然存在。

审计目录保留原输入、完整 PIR、三个候选及其分析、名称映射、完整模块 patch 和运行记录。`model-policy.json.hidden_diagnostic_operands` 按 before/after 记录指令 ID、callee、参数位置、类型及原值。`run.json` 同样记录，即使调用者没有请求发布审计目录，CLI 也返回隐藏数量。

## 输入完整性和评估边界

当前项目接收 LLVM IR，不包含生成这批 Expat 抽取 IR 的上游工具。只有外部声明的 `.str.N` 无法从本项目还原内容。分析会记录直接和常量表达式内的缺失引用；应在上游保留原模块中依赖常量的 initializer，并保持原 linkage/地址语义，不能用另一构建的内容盲目补齐。

字段布局关系、CFG 对应或空模型 diff 都不能代替语义 oracle。回调顺序变化、新增回收循环、handler 计数和检查、真实偏移变化、循环展开后的结构差异仍保留。验证应同时检查减噪、关键指令/边保留、同输入控制和重复运行确定性，并按提交/函数族分组，避免只针对 Top10 调参。
