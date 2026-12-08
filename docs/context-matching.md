# 上下文匹配、结构源码 Diff 与缓存刷新

本次保留 Intel Compact 汇编协议 `elf-intel-v1.1`、Clang/LLVM18、O0～O3、16字段、批次并行与 Rich。未修改 LLVM 优化开关或关闭内联，也未改变源码归一化规则。新增匹配诊断仅写工作目录。

## 改动

`patchir/control_context.py` 使用真实 CFG、LLVM 的支配/后支配、循环深度与回边派生调用控制位置。唯一且两侧可确认的直接调用作为锚点；重复/缺失调用不冒充可靠锚点。循环回边从调用阶段路径中剔除，避免下一轮循环掩盖本轮调用前后身份。匹配结合已配前驱/后继、支配祖先、同类型 PHI 和调用距离支持；位置反转拒绝。插入中间块不会因直接支配父节点改变而被一律拒绝。

现有块种子、边扩展、相似度扩展均检查上下文。相似度候选须互为唯一最佳且与次优保持分差；不要求耗尽旧编号。诊断中的 support 是证据评分，不是校准概率。块拆分/合并保持保守1:1编号；可靠 SSA 可以跨相容块迁移，绝不把多个执行块合成一个编号。

PHI 按结果类型及已确认的(前驱,输入值)独立比较，并迭代传播。循环 PHI 网络可由已匹配块中同类型唯一 PHI 的一条确认边启动；多个竞争 PHI 不用未知 UID 猜配。组中第三个 PHI 改类型不阻止其他值。弱 shape/sequence/opcode 回退不得覆盖已确认的普通 SSA 操作数身份矛盾；真实常量/操作码改变仍保留在文本中。

源码默认 `--source-diff-mode ast`，另有 `line` 对照。使用 tree-sitter C 的完整子树及语句/compound边界，匹配未改整块后在内部行级比较；空块和 else 边界也保留。解析不可靠或缺少依赖时回退 line，工作报告记录原因。算法不改写函数，双向回放逐字验证。前缀逐行协议无法表示任意无末尾换行对，API拒绝不满足要求的非空输入；流水线已有标准化源码带LF，原始 source_before/after 字段保持不变。

匹配协议 `control-context-v1`，源码 Diff `tree-sitter-c-structural-v2`，刷新 `cached-context-refresh-v1`。代码、模式、插件和解析器版本进入缓存身份；既有工作目录不能跨代码版本直接resume。

## 环境及复用已有数据重新生成

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
export PATH="/usr/lib/llvm-18/bin:$PATH"
# 使用装有项目依赖的解释器；缺少AST包会明确回退line。
export PYTHON=/home/jiang/projects/patchdec/patchdec-dataset/.venv/bin/python
"$PYTHON" -m pip install -e .

"$PYTHON" scripts/upgrade_dataset.py refresh \
  --old-work-root /home/jiang/projects/patchdec/runs/cjson_v11_preview \
  --work-root /home/jiang/projects/patchdec/runs/cjson_context_refresh \
  --out /home/jiang/projects/patchdec/dataset_cjson_context_refresh \
  --source-diff-mode ast --no-include-quarantine
```

该命令验证原 Clang18 ELF、完整 LLVM IR 与捕获上下文；要求现有汇编协议，核对原始/归一化汇编四字段逐字相等。只更新源码 Diff，从保存的完整 IR 强制重新运行 PatchIR；不会调用历史 C 编译，也不会复用旧匹配结果。源码、样本ID及汇编文本不变。最终仍是16字段，重新做全局冲突检查与数据划分。

旧3.2/旧汇编工作目录应先按1.1操作指南 `upgrade` 到当前协议，再 refresh；直接刷新发现汇编变化会报错，不静默替换。默认也尝试原隔离样本；上例关闭以只刷新已导出的样本。`--limit 8` 可限制每批最多8个优化变体，数量不是函数对数量。

恢复使用同一命令加 `--resume`；重试失败项加 `--resume --retry-failed`。已有最终发布结果不可覆盖，失败重试使用新的 `--out`。代码/输入/AST依赖变化使用新的 work/out。

输出：新work的 `batch-01/refresh-regression.json`（逐例新旧变化行、匹配覆盖及验证信息）、`refresh-failures.json`、`refresh-report.json`、`refresh.sqlite`；全局为 `refresh-report.json`、`merged.sqlite`。终端刷新有Rich进度，重定向日志时停用动态显示。最终数据由train/validation/test.jsonl及manifest组成。

```bash
"$PYTHON" scripts/upgrade_dataset.py stats \
  --cache /home/jiang/projects/patchdec/runs/cjson_context_refresh/merged.sqlite
"$PYTHON" scripts/upgrade_dataset.py audit \
  --input /home/jiang/projects/patchdec/dataset_cjson_context_refresh \
  --cache /home/jiang/projects/patchdec/runs/cjson_context_refresh/merged.sqlite \
  --verify-native \
  --report /home/jiang/projects/patchdec/runs/cjson_context_refresh/audit.json
```

## cjson 小规模回归：不编译历史项目

项目已经保存本次修改前的真实匹配基线，涵盖 parse_object O1、parse_number O0、print_array O0、SetNumberHelper O0～O3 和 decode_array_index_from_pointer O2。12条缓存案例包括8种独立函数/优化组合。

```bash
"$PYTHON" scripts/regress_cached_context.py \
  --baseline output/context-matching-baseline \
  --out /home/jiang/projects/patchdec/runs/cjson_context_regression
```

out必须不存在。该回归从原完整IR重新执行LLVM18插件，检查原产物哈希、PHI输入/前驱、原始与归一化汇编验证、LLVM verifier、源码/PatchIR双向重建，并输出report.md/report.json及逐例完整分析。SSA覆盖率不是准确率；已知真实角色以额外结构断言验证，不把Verifier当等价证明。

若需要另挖少量新历史，使用新目录，沿用当前汇编及四优化等级：

```bash
WORK_ROOT=/home/jiang/projects/patchdec/runs/cjson_context_new_preview \
DATASET_OUT=/home/jiang/projects/patchdec/dataset_cjson_context_new_preview \
bash scripts/generate_all45.sh \
  --projects cjson --batch-size 1 --batch-processes 1 \
  --global-build-jobs 1 --global-normalize-jobs 1 --global-patchir-jobs 1 \
  --limit-commits 3 --limit-pairs 5 --opts 0,1,2,3 \
  --source-diff-mode ast
```

此命令才会进行少量新编译；本次未执行它或45项目全量编译。

## 测试

```bash
PATH="/usr/lib/llvm-18/bin:$PWD/.venv/bin:$PATH" \
PATCHIR_PLUGIN="$PWD/build/PatchIR.so" \
PATCHDEC_TEST_PYTHON=/home/jiang/projects/patchdec/patchdec-dataset/.venv/bin/python \
PATCHDEC_TEST_FORMAT=/usr/bin/clang-format-18 \
PATCHDEC_UPGRADE_REAL_ROOT=/home/jiang/projects/patchdec/runs/cjson_more \
.venv/bin/python -m pytest -q tests integration_tests
```

人工看目标样本：

```bash
jq -s '.[] | select(.sample_id=="356a9a7cf16d46c3beeb8f1b3bf6141a504ed1d121c9ecfe1227d4a57906379a")' \
  /home/jiang/projects/patchdec/dataset_cjson_context_refresh/{train,validation,test}.jsonl \
  > /tmp/parse_object_context.json
jq -r '.source_normalized_diff, .patchir_diff' /tmp/parse_object_context.json
```
