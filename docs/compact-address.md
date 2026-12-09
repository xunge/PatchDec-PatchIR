# 简洁地址实验视图

独立 profile `lite-v2-compact-address`（地址协议 `1.0-experimental`）保留 Full、Lite V1、Lite V2 原样。16 字段不变；仅三个 PatchIR 字段重新投影，sample_id、源码、汇编和数据划分保持不变。五项 V2 规则仍可独立选择；本入口默认 `--rules all`。

## 语法及安全条件

```llvm
%v = addr.inbounds(%base, %index)
%v = addr.inbounds(%base, %index * 4)
%v = addr(%base, %index * 16 + 8)
%v = load ptr, addr.inbounds(@global0, 8)
```

`addr` 复用现有地址操作名。参数是基址及字节偏移；零偏移项和乘以 1 被省略，全部偏移为零时保留 `0`。不合并独立 SSA 指令，不重新匹配任何身份。

短格式只在原生 LLVM18 模块的 DataLayout 证明 AS0、指针64位、地址索引64位，且所有动态索引类型恰为 i64 时使用。AS0 并不被假定在所有项目都具有64位索引。原始 DataLayout（按模块 SHA256）、短格式默认值、版本、参数及回退策略写入 manifest；每次转换的类型/索引/系数/偏移、地址空间、实际位宽写入 `projection_quality.jsonl`。短格式常量表达式的操作数位置隐含 `ptr`；不会删除 load 的结果类型。

非默认地址空间、不同位宽或需要显式符号扩展/截断的动态索引保留 `addr.calc[.inbounds](typed_base, index_bits=N, offset=C, terms=[iW value * scale,...])`。其索引按 LLVM 的有符号扩展/截断转换为 N 位，非 inbounds 偏移按模 2^N 运算，仅修改指针低 N 位，保留高位。未知类型别名、向量/可伸缩类型、非整型指针或缺失可靠上下文保留原始 GEP并记录原因。

`inbounds` 不是装饰：保留原对象边界约束，以及索引转换、缩放和中间地址计算的有符号溢出 poison 约束。只展开 LLVM 原生类型迭代器证明至多一个非零贡献的路径，且原生 stride/字段偏移可表示。短格式的有符号缩放仍受该约束。多个独立非零贡献或宽索引截断可能携带额外约束，保留原始 GEP；不会因最终偏移相同就忽略中间溢出。

原 V2 仅接受单层 i8 或直接结构体字段，因此保留了 parse_number O0 的三个数组 GEP。新工具通过 LLVM `gep_type_iterator`、`DataLayout`、`StructLayout` 和 `collectOffset` 证明零首索引的 `[64 x i8]` 路径等价于单一字节索引，才转换它们。嵌套数组亦使用原生类型大小计算缩放，不从字符串猜字段偏移。

## 从现有 Full 与缓存导出

使用新输出目录。只构建只读 LLVM18 布局辅助工具，不编译任何历史 C 项目；不运行 CFG/SSA 匹配。保留原生模块及其已有 verifier 结果。

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
export PATH="/usr/lib/llvm-18/bin:$PATH"

.venv/bin/python scripts/project_compact_address.py \
  --input /home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429 \
  --out /home/jiang/projects/patchdec/dataset_cjson_compact_address \
  --rules all \
  --work-cache /home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite \
  --layout-helper build/compact-layout-18 --build-layout-helper \
  --jobs 4 --batch-size 8
```

入口接收 model Full 数据目录；不会覆盖或就地转换既有 V2。复用 Full 中已经对齐的 PatchIR 与编译缓存，独立应用同样的四项非地址 V2 规则及新地址规则。缺少模块时保留 GEP，不猜测布局。显式提供的坏缓存/工具路径属于配置错误。支持实时进度条、独立 SQLite journal、锁和 `--resume`；中断后用相同输入、参数及工具重跑并加 `--resume`，不要再次构建工具改变恢复身份。已成功发布的目录不可覆盖。

独立开启地址规则：`--rules normalize-address-expressions`。关闭地址规则：显式列出其余四项规则，或 `--rules none`。

```bash
.venv/bin/python scripts/project_compact_address.py \
  --input /home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429 \
  --audit /home/jiang/projects/patchdec/dataset_cjson_compact_address \
  --work-cache /home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite \
  --layout-helper build/compact-layout-18

.venv/bin/python scripts/compare_compact_address.py \
  --full /home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429 \
  --v1 output/lite33-final-data \
  --v2 output/lite-v2-33-final-data \
  --compact /home/jiang/projects/patchdec/dataset_cjson_compact_address \
  --tokenizer /home/jiang/share/model/Qwen2.5-Coder-14B/tokenizer.json \
  --work-cache /home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite \
  --layout-helper build/compact-layout-18 \
  --out output/compact-address-comparison

PATH=/usr/lib/llvm-18/bin:$PATH .venv/bin/python -m pytest -q \
  tests/test_compact_address.py integration_tests/test_compact_dataset.py
```

发布前重新投影审计检查原始模块/输入/实现/工具哈希、规则回放与幂等、逐指令 SSA 使用、SSA 定义、CFG、PHI 多重前驱、指令数量、Diff 双向重建及最小编辑距离。额外报告各任务标签冲突、空补丁及按优化等级的真实 tokenizer 统计。相同 ASM 不注入任何新的源码或 IR 标签信息。

统计针对精确字段文本；IR/ASM Pair 输入以两个换行连接，ASM→IR 的输出取 PatchIR Diff，IR→C 输出取归一化源码 Diff，不包含 chat 模板开销。此处输入压缩不代表模型训练效果，也不使省略生命周期/算术约束的 V2 视图与原生 LLVM 完全语义等价。

[33条回归报告](reports/compact-address-33.md)
