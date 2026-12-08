# 33条真实样本：最小源码 Diff、SSA 与任务质量更新

本次实际输入：`/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_072647`。
保留Clang18/LLVM18、Intel Compact、ELF常量、当前函数符号映射、16字段、分批并行和Rich。未改变源码变量/参数/成员归一化，也未修改CFG基本块匹配或LLVM C++优化插件。无全量历史编译。

## 验证结果

- 最终完整测试：**257 passed，77 subtests passed**，无跳过，68.39秒。日志 `/tmp/quality33-tests-release.log`。
- 原33条、10个patch_id、9个目标函数、O0～O3全部保留，sample_id集合不变。
- 原始源码修改157行；归一化C Diff **235→137**，普通行级候选也是137。各样本均不超过自己的行级候选。
- 27条同成本使用AST消歧，6条使用更短行级候选。源码Diff协议升级为 `tree-sitter-c-minimal-v3`，两个候选先分别回放验证，再选择较小成本；AST仅在同成本时优先。
- cJSON_Delete：6→2；print：9→3；cJSON_SetValuestring：15→9；parse_number：75→29。
- PatchIR总修改行661→645；decode_array_index_from_pointer O3：**29→21**，三个请求检查的身份对应均已建立。
- parse_object O1 保持53行；另外从原完整IR重新运行当前匹配器也确认53行，未回退已有改进。
- 源码、归一化源码和四个汇编字段逐字不变；所有源码/PatchIR Diff均双向恢复通过。原生审计33条，issues为空。
- 工作缓存34条（包含原来就未进入训练集的1条）：复用29份已验证PatchIR，重跑decode四个优化变体以及1条缓存不满足复用门槛的IR，共5份。无历史C源码重编译；最终仍33条。

完整逐样本报告：[Markdown](reports/quality33-report.md) / [JSON](reports/quality33-report.json)。原始生成路径：`output/quality33-release-report/report.json` / `report.md`。
最终16字段数据：`output/quality33-release-data`；审计：`output/quality33-release-work/audit.json`。

## 实现说明

源码两个候选都必须通过双向重建；无效AST候选回退已验证行级结果。发生变化的AST子节点区间使用局部行级匹配，不整段重复输出未改行。source_normalized_before/after保持不变，仅更新diff。缓存指纹包含实现、模式及解析器版本。

SSA只补命名证据：freeze插入/消失可以追踪已确认的操作数来源，但freeze不是语义等价操作，原始指令/删除及真实数据依赖变化全部保留。递推累加值需要两个已匹配PHI消费者/前驱角色和至少一个共享已匹配SSA输入；互为唯一候选才接受。没有为样本编号写特殊规则。

划分仍保留显式输入split；全局索引通过patch组与原始before/after源码端点精确哈希建立传递连通分组。任何组件跨split时整组隔离，不任意改分组或只丢第二条。最小数据审计也检查原始端点/patch跨split。当前cJSON_DetachItemViaPointer的两个补丁归入同一关联组件，均在train。索引schema升级为 `pipeline-v3-endpoint-components`，旧缓存不能直接resume；独立刷新会复用旧结果并建立新索引。

可观测性为工作目录内部统计：完整ASM输入是否变化、完整PatchIR输入是否变化、源码显式NULL赋值候选、编译IR和最终PIR的null store计数及其差值。print O0的新增候选为3，编译IR null store增加3、最终PIR增加2，报告IR阶段增量减少1。它是计数层面的证据，不声称识别了哪一条源语句；不把源码信息补到ASM/PIR。volatile/atomic null store亦计数。最终16字段不增加统计信息。

## 复用现有数据重新生成

输出必须是新目录。使用装有项目依赖的解释器。

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
export PATH="/usr/lib/llvm-18/bin:$PATH"
export PYTHON=/home/jiang/projects/patchdec/patchdec-dataset/.venv/bin/python
"$PYTHON" -m pip install -e .

"$PYTHON" scripts/upgrade_dataset.py refresh \
  --old-work-root /home/jiang/projects/patchdec/runs/cjson_examples_20261208_072647 \
  --work-root /home/jiang/projects/patchdec/runs/cjson_quality33_refresh \
  --out /home/jiang/projects/patchdec/dataset_cjson_quality33 \
  --source-diff-mode ast \
  --patchir-policy affected \
  --recompute-functions decode_array_index_from_pointer \
  --no-include-quarantine
```

`--patchir-policy affected` 对指定函数重跑PatchIR，其余优先复用；缺少合格缓存时仅重跑IR。`recompute`为兼容原接口的默认值；`reuse`为严格仅复用，缓存不合格就记录失败。重用仍检查原产物、上下文、源码端点、函数身份、插件/视图、IR哈希和PatchIR补丁回放，仅容许等价源码Diff编码变化。

同一代码和输入中断后，原命令加 `--resume`。失败重试加 `--resume --retry-failed`，如已有发布输出，应换新的 `--out`；代码/模式/依赖变化使用新work。工作目录 `batch-01/refresh-regression.json` 提供全部处理行的统计，`merged.sqlite`保留验证结果。

```bash
"$PYTHON" scripts/upgrade_dataset.py audit \
  --input /home/jiang/projects/patchdec/dataset_cjson_quality33 \
  --cache /home/jiang/projects/patchdec/runs/cjson_quality33_refresh/merged.sqlite \
  --verify-native \
  --report /home/jiang/projects/patchdec/runs/cjson_quality33_refresh/audit.json

"$PYTHON" scripts/report_training_quality.py \
  --before /home/jiang/projects/patchdec/dataset_cjson_examples_20261208_072647 \
  --after /home/jiang/projects/patchdec/dataset_cjson_quality33 \
  --cache /home/jiang/projects/patchdec/runs/cjson_quality33_refresh/merged.sqlite \
  --out /home/jiang/projects/patchdec/runs/cjson_quality33_report
```

## 任务去重：只作用于训练转换

```bash
"$PYTHON" scripts/convert_training_sft.py \
  --input /home/jiang/projects/patchdec/dataset_cjson_quality33 \
  --output /home/jiang/projects/patchdec/dataset_cjson_quality33_sft \
  --deduplicate
```

生成三个任务子目录，各有train/validation/test.jsonl，记录为sample_id/input/output。ASM输入为完整归一化before/after字符串的JSON数组；PatchIR输入为完整全上下文PatchIR Diff。C/PIR标签逐字采用精简数据中的Diff。训练读取时选择对应任务并提供其任务提示词。

当前数据转换结果：ASM→C 28条、ASM→PatchIR 28条、PatchIR→C 27条，冲突隔离0。去掉 `--deduplicate` 保留33条变体；冲突检查仍启用。相同输入不同标签或跨split的整组全部隔离。相同输入和标签时确定性保留一条，所有成员/优化等级保存在provenance.json；quarantine.json记录被隔离的全部成员。不会修改原始16字段文件。转换器目前在内存中组织输入，超大数据应按可用内存规划运行。

## 少量新历史示例（本次未执行）

```bash
WORK_ROOT=/home/jiang/projects/patchdec/runs/cjson_minimaldiff_preview \
DATASET_OUT=/home/jiang/projects/patchdec/dataset_cjson_minimaldiff_preview \
bash scripts/generate_all45.sh \
  --projects cjson --batch-size 1 --batch-processes 1 \
  --global-build-jobs 1 --global-normalize-jobs 1 --global-patchir-jobs 1 \
  --limit-commits 3 --limit-pairs 5 --opts 0,1,2,3 \
  --source-diff-mode ast
```

## 测试与改动清单

```bash
PATH="/usr/lib/llvm-18/bin:$PWD/.venv/bin:$PATH" \
PATCHIR_PLUGIN="$PWD/build/PatchIR.so" \
PATCHDEC_TEST_PYTHON=/home/jiang/projects/patchdec/patchdec-dataset/.venv/bin/python \
PATCHDEC_TEST_FORMAT=/usr/bin/clang-format-18 \
PATCHDEC_UPGRADE_REAL_ROOT=/home/jiang/projects/patchdec/runs/cjson_more \
.venv/bin/python -m pytest -q tests integration_tests
```

- `source_diff.py`及结构Diff测试：P0最小候选选择、局部匹配和诊断。
- `patchir/ssa_roles.py`、`align.py`及真实decode O3分析夹具/测试：freeze来源、PHI反馈角色；CFG匹配代码不变。
- `task_data.py`、`scripts/convert_training_sft.py`及测试：任务去重和全组冲突隔离。
- `store.py`、`minimal.py`及测试：端点传递组件、索引、审计和schema版本。
- `refresh.py`、`upgrade.py`及测试：受影响函数策略、严格缓存复用、更新Diff计数。
- `visibility.py`、`augment.py`及测试：内部可观测性统计。
- `scripts/report_training_quality.py`：逐样本实际回归与质量报告。

独立审查发现并修复了volatile/atomic null store漏计、组件查询缺少索引造成的二次复杂度。最终EXPLAIN确认按component索引查找；其余审查未发现新的确证问题。统计覆盖率、重建及Verifier结果均不等同于通用语义等价证明。
