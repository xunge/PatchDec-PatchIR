# PatchIR-Lite V2 独立实验视图

Full 与 Lite V1 继续冻结，原 `--patchir-profile full`、`--patchir-profile lite` 和 V1 投影代码不变。V2 从已对齐、已符号归一化的 model Full 开始，使用独立入口，不重新执行 CFG/SSA 匹配、源码/汇编归一化或历史 C 编译。Clang/LLVM18、O0～O3、Intel Compact、ELF 常量和16字段保持不变。

冻结 SHA256 清单位于 `tests/fixtures/lite_v2/frozen.json`，包含 Full/V1 相关实现及真实33条数据文件。此次从 Full 重新导出的 V1 train.jsonl 与原 V1 字节一致。V2 是不可执行的抽象训练表示；省略 lifetime 或运算约束后，不声称与标准 LLVM IR 完全语义等价。

## 五条规则彼此独立

| `--rules` 中的规则 | 行为与限制 |
|---|---|
| `strip-inferred-attributes` | 直接复用冻结的 V1 属性规则；不隐式启用其他规则 |
| `strip-lifetime-intrinsics` | 仅省略明确识别、无结果赋值的 `call void @llvm.lifetime.start/end.pN(i64常量, 匹配地址空间的ptr)`；带ABI/未知参数属性或其他形式保留并报告原因 |
| `abstract-arithmetic-flags` | add/sub/mul/shl 的 nuw/nsw，zext 的 nneg；不删除运算本身、freeze、inbounds、其他运算标志、atomic、volatile、ABI或调用约定 |
| `normalize-memory-intrinsics` | 支持 llvm.memset.pN.iW、llvm.memcpy.pN.pM.iW、llvm.memmove.pN.pM.iW 的明确 void call 签名；原始带类型参数完整保留；未知/inline/特殊调用形式保留 |
| `normalize-address-expressions` | LLVM18 DataLayout/GEP collectOffset/StructLayout 计算字节偏移；支持可靠的动态符号项及常量 GEP；无法证明类型或 poison 约束保持时保留 GEP |

默认 `--rules none`，V2 Before/After 与 Full 文本相同；Diff 独立计算最短插入/删除距离，可能选择不同的等长最短路径。`--rules all` 是显式开启全部规则。只写某几条规则即关闭其余规则，禁止把 all/none 与规则名混用。manifest 记录启用/禁用规则、顺序、版本、参数、代码/原数据/缓存/布局助手哈希。

V1 与 Full 既有 model 渲染器已省略的信息不会补造；本页“保留”以 Full 中实际存在的文本为准。未知 intrinsic 不转成自定义操作；若单独启用 V1 属性规则，调用属性仍遵循该规则。

## 内存与地址语法

```text
memset(ptr align 8 %dst, i8 0, i64 %len, i1 true)
memcpy(ptr %dst, ptr %src, i64 %len, i1 false)
memmove(ptr %dst, ptr %src, i64 %len, i1 false)

%v = addr.calc.inbounds(ptr %base, index_bits=64, offset=0, terms=[i64 %index * 1])
%v = load ptr, ptr addr.calc.inbounds(ptr @global0, index_bits=64, offset=8)
```

内存操作按名称区分 fill、无重叠 copy、允许重叠 move，不能互换。第四个原始 i1 参数为 volatile；原始类型、地址空间、长度及当前 Full 中存在的 align/ABI 属性保持。未支持的调用约定、tail 约束、operand bundle、元数据等形式采取原文回退，不猜测语义。

地址的 offset 与 terms 是 LLVM 给出的字节偏移。索引按原 iW 类型有符号扩展/截断到 index_bits，偏移运算模 2^N；指针加法只更新低 N 位，保留较高位。所有 SSA 名称和符号保留，不增加临时 SSA。DataLayout 来自哈希绑定的原完整模块；不是从源码、GEP文本正则或机器类型大小猜测。

`.inbounds` 还携带原路径的 poison/边界约束，不能只看最终偏移是否相抵。第一版仅对可证明的简单路径转换：不宽于索引宽度的单个 i8 索引，或首索引为0、字段索引为常量且未截断 StructLayout 偏移可表示的直接结构体字段路径。其他 inbounds 多级/动态路径保留 GEP；命名 model 类型别名没有可靠映射时保留；非 integral/scalable/向量/特殊表达式等无法证明的情况也保留并记录原因。动态普通 GEP 可使用 LLVM 线性符号偏移。不改变真实模块或编译优化。

## 从已有 Full 导出 V1 和 V2

输出目录必须尚不存在；下面使用新目录，未自动启动历史编译。

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
export PATH="/usr/lib/llvm-18/bin:$PATH"
export PYTHON=/home/jiang/projects/patchdec/PatchDec-PatchIR-1.0/.venv/bin/python
export FULL=/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429
export CACHE=/home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite
export V1=/home/jiang/projects/patchdec/dataset_cjson_lite_v1_frozen_export
export V2=/home/jiang/projects/patchdec/dataset_cjson_lite_v2_experiment

# 冻结 V1 的原入口。
"$PYTHON" -m patchdec_pipeline project-patchir \
  --input "$FULL" --out "$V1" --jobs 4 --batch-size 8 --progress

# 仅构建独立的 LLVM18 布局查询助手，不构建/修改历史 C 项目或 PatchIR 插件。
# 后续运行已有助手时省略 --build-layout-helper。
"$PYTHON" scripts/project_patchir_v2.py \
  --input "$FULL" --out "$V2" --rules all \
  --work-cache "$CACHE" \
  --layout-helper /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0/build/lite-layout-18 \
  --build-layout-helper --jobs 4 --batch-size 8 --progress
```

Full 仍使用原独立目录；V1/V2 各有自己的 train/validation/test.jsonl，均为相同16字段，只替换三个 patchir 字段，sample_id、patch_id、split 和其余13字段逐字一致。原 Full/V1 不覆盖。单个JSONL输入按既有约定视为train；严格继承三方划分时请传入含split文件的Full目录。

例如仅启用生命周期规则：

```bash
"$PYTHON" scripts/project_patchir_v2.py \
  --input "$FULL" \
  --out /home/jiang/projects/patchdec/dataset_cjson_v2_lifetime_only \
  --rules strip-lifetime-intrinsics --jobs 4 --batch-size 8
```

例如保留地址原文、开启其余四条规则：

```bash
"$PYTHON" scripts/project_patchir_v2.py --input "$FULL" \
  --out /home/jiang/projects/patchdec/dataset_cjson_v2_without_address \
  --rules strip-inferred-attributes strip-lifetime-intrinsics \
          abstract-arithmetic-flags normalize-memory-intrinsics \
  --jobs 4 --batch-size 8
```

只使用前四种规则时不需要布局助手或原模块。缺少原模块、类型证据或未提供缓存/助手时，只保留原 GEP 并记录 fallback；显式指定不存在/损坏的缓存或助手路径会报配置错误；不会自动重编译缺失的历史项目。缓存必须含与该16字段 Full 行完全一致的原工作证据，不能拿其他匹配版本的缓存猜测。

默认线程队列按 batch-size 有界，SQLite journal 每批提交，Rich 显示进度，临时目录原子发布。中断后原命令追加 `--resume`；代码、规则、输入、上下文缓存或助手变化时拒绝复用旧 journal。任务/分析元数据仍有内存占用，大数据按内存规划。原生成器每5项目一批/9进程等参数没有改变；本次没有启动45项目构建。

## 三方统计、独立规则消融和审计

```bash
"$PYTHON" scripts/compare_patchir_v2.py \
  --full "$FULL" --v1 "$V1" --v2 "$V2" \
  --tokenizer /home/jiang/share/model/Qwen2.5-Coder-14B/tokenizer.json \
  --work-cache "$CACHE" \
  --layout-helper /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0/build/lite-layout-18 \
  --out /home/jiang/projects/patchdec/runs/cjson_full_v1_v2_analysis

"$PYTHON" scripts/project_patchir_v2.py --input "$FULL" --audit "$V2" \
  --work-cache "$CACHE" \
  --layout-helper /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0/build/lite-layout-18

"$PYTHON" -m patchdec_pipeline audit-profile --input "$V1" --full "$FULL"

# 原16字段 Full 对应的原始 ELF/LLVM/context 验证；Lite 不交给 LLVM Verifier。
"$PYTHON" scripts/upgrade_dataset.py audit --input "$FULL" --verify-native \
  --report /home/jiang/projects/patchdec/runs/cjson_full_native_audit.json

"$PYTHON" scripts/audit_patchir_globals.py \
  --work-cache "$CACHE" \
  --layout-helper /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0/build/lite-layout-18 \
  --out /home/jiang/projects/patchdec/runs/cjson_global_reference_audit.json
```

`compare_patchir_v2.py` 默认同时运行每条规则单独开启的内存内消融统计；`--no-ablations` 跳过它们，不生成额外训练目录。使用真实本地 tokenizer.json，记录 SHA256，add_special_tokens=False，缺失时报错。report.json 和 samples.jsonl 包含 Before/After/Diff 行数、修改行数、字符数、token 数、mean/median/p90/p95/p99/max、按优化等级分组、独立规则效果、空补丁及任务冲突。三方 ID 不一致会明确记录缺失，而不把交集冒充完整配对。

V2 验证按规则执行：编辑证书与确定性重放、幂等性、Diff 双向重建和最小插入/删除距离；SSA 定义引用、每条指令的 SSA 引用顺序/次数、块/SSA 身份、CFG/PHI 多重前驱。仅删除无结果 lifetime 调用时允许指令数减少，其他真实计算/内存访问保留；对应引用只允许从该辅助调用中移除。类型标识符与 SSA 值按语法位置区分，不能因为同名或行末相邻而跳过值检查。结构计数在旁路 projection_quality.jsonl 中，不混入16字段。

## 训练质量与全局引用

```bash
"$PYTHON" scripts/convert_training_sft.py --input "$V2" \
  --output /home/jiang/projects/patchdec/dataset_cjson_v2_sft \
  --tasks all --deduplicate
```

沿用五个任务。每个 profile 分别检查 ASM→IR、IR→C 及其他任务的输入/标签冲突，冲突整组隔离。空 V2 补丁仍保留在16字段归档，IR相关任务独立排除；`direct/asm_to_c` 来自有效 Full，保证仅 V2 不合格不会丢弃直接基线。`common/<task>/{full,lite-v2}` 提供双方任务合格且分别去重的同 ID 配对子集，配对交集不能代替原始变体归档。

print O1 的专项审计读取原缓存中的 IR alias 映射，再核对哈希绑定的原 LLVM global、真实 ELF OBJECT 符号、DataLayout 字段偏移、初始化及函数机器码重定位。真实样本中 `pir_only0` 可关联到 `.data` 的24字节 global_hooks，0/8/16偏移分别重定位到 malloc/free/realloc；两侧各有7个机器码引用。只证明对象文件身份及初始布局，不证明运行时可变全局的值。继续保留 pir_only0 和原汇编，审计信息仅写旁路报告；解析不可靠时记录原因。

## 回归与已知结果

```bash
export PATH="/usr/lib/llvm-18/bin:$PATH"
.venv/bin/python -m pytest -q -rs tests integration_tests
.venv/bin/python -m pytest -q tests/test_lite_v2.py tests/test_lite_v2_layout.py \
  tests/test_lite_v2_analysis.py tests/test_lite_v2_globals.py tests/test_lite_v2_real.py \
  integration_tests/test_lite_v2_dataset.py
```

实际33条及额外 SetNumberHelper O0～O3 的结果、逐样本数值、规则消融和冻结校验见 [V2回归报告](reports/patchir-lite-v2-33.md)。V2不同规则有不同取舍：显式地址语法可能增加 token，不能把所有规则叠加当作压缩率最优方案。未启动模型训练，表示长度变化不等于训练效果提升。
