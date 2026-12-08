# 匹配与源码 Diff 改进验证报告

2026-12-08。设计已获确认，实现及独立只读审查完成。保留Clang/LLVM18、Intel Compact、16字段以及真实优化/内联差异，未启动全项目历史编译。

## 测试

最终完整测试：**239 passed，77 subtests passed**，62.65秒；无跳过项。命令见[操作指南](context-matching.md)。日志 `/tmp/context-full-tests-release.log`。本地AST依赖安装后，之前可选语法测试本次也运行。

9项专项匹配测试覆盖真实PHI部分匹配、重复调用区域误配、无输入证据PHI拒绝、调用回边/重复锚点、支配顺序、歧义拒绝、已确认操作数变更拒绝、SSA传递支配锚点，以及unique种子抢占入口。真实Clang18 ELF常量/NaN/O0-O3回归包含在完整测试中。

结构源码测试覆盖完整插入语句块、重复括号/return/goto、空嵌套块/else、解析失败回退、内部双向回放失败回退、末尾换行协议，以及真实parse_object/print_array新增if的完整三行与旧闭括号归属。

缓存刷新测试限制编译器/构建命令调用，确认强制新PatchIR、源码/四汇编字段不变、16字段、原生LLVM验证、恢复不重复重算，以及解析器/模式变化拒绝混用。

## 真实缓存对比

12条案例、8种独立函数/优化组合，使用本次代码修改前保存的匹配基线。所有案例原始ELF/IR/上下文重新核验，完整变换模块通过LLVM18 verifier，源码和PatchIR均通过双向重建。

| 函数 | 优化 | PatchIR变化行 旧→新 | SSA匹配 旧→新/总数 | 块匹配 旧→新/总数 |
|---|---|---:|---:|---:|
| parse_number | O0 | 118 → 120 | 44 → 41 / 71 | 18 → 17 / 25 |
| cJSON_SetNumberHelper | O0 | 5 → 5 | 7 → 7 / 8 | 6 → 6 / 8 |
| cJSON_SetNumberHelper | O2 | 7 → 9 | 6 → 6 / 7 | 4 → 4 / 6 |
| decode_array_index_from_pointer | O2 | 12 → 16 | 18 → 17 / 20 | 7 → 7 / 7 |
| print_array | O0 | 8 → 8 | 41 → 41 / 44 | 18 → 18 / 20 |
| parse_object | O1 | 77 → 53 | 121 → 123 / 124 | 47 → 47 / 49 |
| cJSON_SetNumberHelper | O1 | 7 → 9 | 6 → 6 / 7 | 4 → 4 / 6 |
| cJSON_SetNumberHelper | O3 | 7 → 9 | 6 → 6 / 7 | 4 → 4 / 6 |

parse_object O1：变化行77→53，SSA保持率97.58%→99.19%。PHI汇合块和两个指针PHI对应已建立；i32→i1状态值保持新身份；调用后空白跳过块不再配到parse_string前。块覆盖率相同不代表配对相同，角色断言用于检查这次修正。

其他案例Diff可能增加：入口身份受保护，确认的操作数/调用上下文矛盾会拒绝旧编号，不能用短Diff作为正确性证据。parse_number保留真实单环→双环变化；decode O2保留真实优化差异。SetNumberHelper的NULL入口/原计算块拆分显示出来，NaN ELF常量不受本次改动影响。

表中SSA与块数字是覆盖率，不是全局匹配准确率。准确性仅对已有角色/边/调用锚点做明确断言；无完整人工gold映射，不能给出全局准确率。LLVM verifier不是语义等价证明。

完整逐例变化、原模块SHA256、结构断言、AST有效模式及各阶段分析见 `output/context-matching-release-regression/report.json` 和 report.md。

## 产物与命令

缓存刷新和小规模回归命令见[上下文匹配操作指南](context-matching.md)。默认AST模式需要使用装有项目依赖的解释器；system Python若缺parser会明确回退line。独立审核发现的操作数回退、支配锚点遗漏、unique种子绕过及空块/解析器指纹问题均已增加回归并修复。

本次新增/修改文件：

- `patchir/control_context.py`、`align.py`、`alignment_quality.py`：控制上下文、保守块/SSA匹配和诊断。
- `patchdec_pipeline/source_diff.py`、`scripts/generate_source_diffs.py`、`scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py`：源码专用AST Diff、回退/重建、模式/依赖指纹；IR通用Diff不变。
- `patchdec_pipeline/refresh.py`、`upgrade.py`：强制重算PatchIR的独立refresh命令、不可变验证、恢复及报告。
- `patchdec_pipeline/generation.py`：源码Diff模式参数传递及冻结。
- `scripts/regress_cached_context.py`：复用原完整IR运行实际回归并生成对比。
- `tests/test_context_alignment.py`、`test_structural_source_diff.py`、`integration_tests/test_refresh.py`、`tests/fixtures/context_parse_object/`：失败复现/真实样本/生命周期测试。
- `pyproject.toml`：声明tree-sitter C依赖。README、操作指南、设计和执行计划同步更新。

汇编提取核心和LLVM C++优化插件没有修改；不要求重建插件。

## 最终缓存发布

最终代码对现有cjson预览63条变体强制重算PatchIR：63成功、0失败，62条进入最终16字段数据集；1条因源码非空但PatchIR为空而继续隔离，未降低门槛。62条逐字检查原始/归一化源码及四汇编字段均保持不变。最终目录 `output/context-release-data`；逐例刷新报告 `output/context-release-work/batch-01/refresh-regression.json`，人工查看样本 `output/context-release-parse-object.json`。原先7条隔离样本未纳入这次正式刷新。

最终62条又执行 `audit --verify-native`，重新核验Clang18 ELF/IR/上下文及汇编渲染，issues为空；报告 `output/context-release-work/audit.json`。
