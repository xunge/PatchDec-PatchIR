# PatchDec V3.2.3 — Function-Level Symbol Normalization

## 目标及兼容性

默认 `function-only`：模型输入为目标函数修改前、修改后完整汇编，输出为完整的 `source_canonical_diff`。只统一能通过 ELF 证据确认的函数符号，包括目标函数、递归、直接调用/尾调用、可确认的函数地址引用。目标函数固定 `func0`，其他自定义函数按 Before 后 After 首次出现顺序编号。`--allow-stdlib` 保留经二进制判断的未定义标准库符号，并在源码侧校验对应关系。不用 AST、IR 或其他优化变体决定默认输入编号。

指令从已保存的 ELF 重新解码，保持指令顺序、寄存器、立即数、内存操作数、地址和原始跳转表示；修正 objdump 的函数目标注释，并保留 ELF 重定位。非函数重定位保留原始 section/符号表达式，不做数据对象编号，不追加数据字节，不生成汇编 diff，不执行跨版本基本块/数据对象对齐。因重新解码和格式化，文本不保证与旧 `assembly_before` 逐字节相同；原字段不覆盖。`full-semantic` 为可选的 V3.2.2 风格输入投影，仍保留基本块/数据对象归一化，但 V3.2.3 两种模式均不生成汇编 diff。旧 V3.2.2 文件不会被覆盖。

注意：为进行边界、指令、重定位与可观测性验证，默认模式内部仍解析 ELF 基本块和部分已命名数据对象；这些不参与默认数据编号及输出。全局变量和函数指针对象保持二进制原始名称；源码侧仍独立归一化。标准库以外的未知 NOTYPE 地址引用不强行判为函数；同一对 ELF 中有直接调用证据的同名符号可用于地址引用。源码侧不可见函数不注入汇编。对只改变数据内容而默认输入未携带该内容的样本保守隔离。

源码侧继承 V3.2.2 深度语义归一化、双侧同步回退及整模块 IR 检查。新增同序号指针参数类型变化匹配（固定参数数量且已有锚点不冲突）、引用冲突分类、源码侧独有符号分类、路径级测试/示例候选分类，以及仅在非常窄的直接标量成员访问子集确认尾部新增字段不影响目标函数时放行布局变化。其他布局变化仍隔离。该分析不是形式化程序等价性证明。剩余复杂 AST 声明、成员解析和隐式宏问题继续采用原有验证/隔离机制，未对未提供的真实失败样本宣称修复。

支持现有 V3.1 上下文存储、原始 JSONL 和原始 `.o`/`.ll`。不需重新构建历史项目，但必须重新执行 stats，不能复用 V3.2.2 SQLite。`--verify-ir` 会在保存的上下文上离线编译验证。仅支持有明确函数符号及非零范围的 x86-64 小端 ET_REL。尚不支持完全 strip 链接二进制的通用恢复。

## 安装与专项回归

在项目根目录解压：

```bash
unzip patchdec_v3_2_3.zip
sudo apt install -y clang-14 llvm-14 clang-format-14 libclang-14-dev binutils
python -m pip install pyyaml
python scripts/patchdec_v323/test_policy_v323.py
python scripts/patchdec_v323/test_binary_v323.py --clang clang-14 --objdump llvm-objdump-14
python scripts/patchdec_v323/selftest_v323.py \
  --clang clang-14 --objdump llvm-objdump-14 --clang-format clang-format-14 --jobs 4 \
  --only pointer_type_change layout_tail_irrelevant switch_scope callback_typedef external_layout unrelated_function external_data rename
```

省略 `--only ...` 可运行扩展测试。`test_full_semantic_v323.py` 验证可选旧风格二进制投影。可指定 `--libclang /usr/lib/llvm-14/lib/libclang.so.1`（selftest/stats）。本地已实测的是 Clang/libclang 17 的专项测试、8 对合成补丁（16 个真实编译变体）、两种模式导出与深度审计。无 Clang 14 或 clang-format 可用；真实项目仍需 pilot 验证。详见 TEST_RESULTS.json。

## 同口径 300 对 pilot（推荐）

```bash
for PROJECT in cjson libgit2 lz4; do
  python scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py stats \
    --inputs data/dataset_patch31_batch1 \
    --context-store workspace_v31/cache/contexts_v31 \
    --cache "data/normalization/v323_pilot_${PROJECT}.sqlite" \
    --projects "$PROJECT" --limit-pairs 100 \
    --clang clang-14 --clang-format clang-format-14 --objdump llvm-objdump-14 \
    --jobs 8 --allow-stdlib --verify-ir \
    --symbol-mode variant-local --assembly-mode function-only || break
  python scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py export \
    --cache "data/normalization/v323_pilot_${PROJECT}.sqlite" \
    --require-units --out "data/dataset_patch323_pilot_${PROJECT}" || break
done
```

默认不启用 `--require-consistent`（不同优化变体独立编号）。`--require-consistent` 作为额外研究筛选可选。默认不启用 `--exclude-test-code`（基于源文件路径的启发式，仅为候选分类，可能误判）。若要隔离测试、示例和基准候选代码，可在 export 添加该选项。不要使用 `--include-uncertain` 生成正式 SFT。`--symbol-mode pair-shared` 和 `--assembly-mode full-semantic` 分别适合多视图研究/消融实验，需要新的缓存。不要混合不同输入协议。无 `--verify-ir` 的结果默认隔离。

## 核查及比较

```bash
python scripts/patchdec_v323/audit_export_v323.py \
  --inputs data/dataset_patch323_pilot_cjson data/dataset_patch323_pilot_libgit2 data/dataset_patch323_pilot_lz4 \
  --deep --objdump llvm-objdump-14 --report data/v323_pilot_audit.json

for PROJECT in cjson libgit2 lz4; do
  echo "========== $PROJECT =========="
  jq '{total: .total | {input_pairs,retained_pairs,input_variants,retained_variants,checks,quality_flags,quality_flag_combinations,source_symbol_categories,layout_impact_categories,source_path_classes,cross_opt,rejected_variants_by_reason},export_policy_counts}' \
    "data/normalization/v323_pilot_${PROJECT}.sqlite.report.json"
  jq '{unique_pairs,variants,quarantine_rows,quarantine_flags,rejected_rows}' \
    "data/dataset_patch323_pilot_${PROJECT}/manifest.json"
  python scripts/patchdec_v323/compare_v322_v323.py \
    --v322-cache "data/normalization/v322_pilot_${PROJECT}.sqlite" \
    --v323-cache "data/normalization/v323_pilot_${PROJECT}.sqlite"
done
```

审计验证函数边界、重定位、源码/汇编可见函数映射、两份汇编完整性、源码和 IR 补丁双向重建、输入冲突及跨集合泄漏。`--deep` 重新解码原始 ELF 验证输入。对 pair-shared 仅验证当前变体覆盖及重建，不验证整个共享集合的编号决策。合并多个批次后应再运行一次全局审计；发现冲突需重新筛选，审计不修改数据。`compare_v322_v323.py` 比较相同 sample_id，统计两个完整输入的行数/字节数，不计算汇编补丁。

```bash
python scripts/patchdec_v323/inspect_examples.py \
  --inputs data/dataset_patch323_pilot_cjson data/dataset_patch323_pilot_libgit2 data/dataset_patch323_pilot_lz4 \
  --per-project 10 --seed 42 --include-assembly --include-mapping > patch323_examples.txt
```

输出原始源码补丁、语义归一化补丁、训练规范化补丁，以及分开的完整 Before/After 汇编，不输出汇编补丁。

## 全量构建

```bash
python scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py stats \
  --inputs data/dataset_patch31_batch1 \
  --context-store workspace_v31/cache/contexts_v31 \
  --cache data/normalization/v323_batch1.sqlite \
  --clang clang-14 --clang-format clang-format-14 --objdump llvm-objdump-14 \
  --jobs 16 --allow-stdlib --verify-ir --symbol-mode variant-local --assembly-mode function-only

python scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py export \
  --cache data/normalization/v323_batch1.sqlite --require-units \
  --out data/dataset_patch323_batch1_normalized
```

`--resume` 只用于相同配置和代码版本的未完成 `.sqlite.tmp`。`--reuse-cache OLD --retry-rejected --cache NEW` 只允许相同 V3.2.3 代码/配置/输入快照的成功结果，拒绝跨版本缓存。保持 `.o`、`.ll` 和上下文存储完整。原始数据目录不改变；新版导出移除历史 `assembly_diff` 与 `assembly_normalized_diff`，旧文件保持不变。

## 推理与训练协议

```bash
python scripts/patchdec_v323/normalize_binary_pair_v323.py \
  --before before.o --after after.o --function target_function \
  --objdump llvm-objdump-14 --allow-stdlib --assembly-mode function-only --out binary_pair.json
```

训练输入只取 `assembly_normalized_before`、`assembly_normalized_after`，标签取 `source_canonical_diff`。不要拼接源码映射、类型布局、历史上下文、IR 或 `binary_symbol_mapping` 等辅助元数据。示例：

```python
sample = {
    'instruction': 'Recover the complete normalized C source patch from the two assembly functions.',
    'input': 'Before assembly:\n' + row['assembly_normalized_before'] + '\nAfter assembly:\n' + row['assembly_normalized_after'],
    'output': row['source_canonical_diff'],
}
```

函数地址数字仍保留；单变体编号由当前 ELF 对生成。对无法从输入恢复的字符串、数组内容、优化消除的源码函数、结构体类型等，无法保证精确源码重建；不要把检查通过等同于功能等价或完整可恢复。完整数据/上下文可供以后独立研究，但不加入当前模型输入。
