# PatchIR-Lite

Lite 是现有已对齐、已符号归一化 Full 模型文本的确定性属性投影。默认仍为 `--patchir-profile full`。Lite 不改 CFG/SSA 对应、源码、Intel Compact 汇编、ELF 常量、编译参数或 O0～O3；Clang/LLVM 18 保持不变。`--view native` 与 Lite 互斥。Lite 是抽象训练表示，不能作为可执行 LLVM IR，也不能据此声称 LLVM 语义等价。

只在函数头、返回值、参数及调用属性位置省略明确白名单：链接/地址属性 internal、private、unnamed_addr、local_unnamed_addr、dso_local；推断属性 nocapture、readonly、writeonly、readnone、nonnull、noundef、returned、nofree、nosync、willreturn、mustprogress、dereferenceable(N)、dereferenceable_or_null(N)；优化提示 alwaysinline、noinline、inlinehint、optnone、optsize、minsize、cold、hot。字符串、符号名称、元数据及非属性位置不作全局替换。未知属性保留。

ABI、调用约定、tail/musttail/notail、align、freeze、算术/浮点标志、volatile、atomic 及 ordering 保留。这里“保留”以已有 Full 文本为准：历史 model 渲染器已省略的 tail、普通 align 等不会由 Lite 猜测补回，也不借此改写 Full。跨版本块和 SSA 名称不重新编号。

两侧单独投影，再以 Hirschberg LCS 计算固定行序下最短插入/删除 Diff。不能可靠解析的输入记入 failures.jsonl；未支持的多行签名、表达式 callee/inline asm 调用等采取拒绝投影。词法删除证书和逐块结构指标覆盖指令数、SSA 定义/引用次数、重复 CFG 边、PHI 输入、调用、访存、常量和完整剩余 token 指纹；另检查幂等性、双向重建及最短编辑距离。这些检查不替代原生 LLVM Verifier。

## 复用已有33条数据

以下命令在项目根目录执行。转换只读已有16字段数据，不调用编译器、opt、块匹配、SSA 匹配或源码归一化。输出和工作目录必须独立，输出目录必须尚不存在。原 Full 不覆盖。

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
export PYTHON=/home/jiang/projects/patchdec/PatchDec-PatchIR-1.0/.venv/bin/python
# tokenizers 仅比较分析需要；已有环境已安装。
"$PYTHON" -m pip install 'tokenizers>=0.20'
export FULL=/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429
export LITE=/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429_lite

"$PYTHON" -m patchdec_pipeline project-patchir \
  --input "$FULL" --out "$LITE" \
  --jobs 4 --batch-size 8 --progress \
  --work-root /home/jiang/projects/patchdec/runs/cjson_lite_projection
```

也支持 `--input "$FULL/train.jsonl"`，单文件默认 train；没有 manifest 的单文件必须由调用者保证是 model Full 文本。目录输入若明确标记 native 则拒绝。线程工作队列按 batch-size 有界，SQLite journal 每批提交，发布使用临时目录与原子改名；中断后用完全相同命令追加 `--resume`。输入、代码、规则或源 manifest 变化时拒绝复用旧 journal。任务集合/分析统计目前在内存组织元数据，大数据需考虑内存；投影文本工作缓存放在磁盘。

Full/Lite 均保持相同16字段，只替换 patchir_before、patchir_after、patchir_diff，sample_id/split 不变。manifest 中记录 profile、profile/rule version、属性白名单、源版本、身份和继承的划分信息；无上游 split_seed 时不伪造种子。投影质量、失败和任务统计均为旁路文件，不进入训练行。

空 Lite 修改保留在16字段归档，禁止伪造变化。五个任务各自检查空标签、同输入不同标签和跨 split 输入，冲突整组隔离；直接 ASM→C 不受仅 Lite 为空的影响。`common/<task>/{full,lite}` 是该任务双方均合格、实际输入标签分别唯一且相同 sample_id 的配对子集，`common/all_tasks` 是各任务代表集合的交集。原始归档保留不同优化等级，去重只在这些实验子集和 SFT 转换应用。

若 Lite 因不支持语法而投影失败，仍从有效 Full 行独立生成 `direct/asm_to_c` 基线（其 manifest 明确标记 Full 证据），可对该目录用 `convert_training_sft.py --tasks asm_to_c` 转换。配对比较集只保留双方可用样本，直接基线不因 Lite 失败丢样本。

## 对比和审计

```bash
"$PYTHON" -m patchdec_pipeline compare-patchir \
  --full "$FULL" --lite "$LITE" \
  --tokenizer /home/jiang/share/model/Qwen2.5-Coder-14B/tokenizer.json \
  --out /home/jiang/projects/patchdec/runs/cjson_full_lite_analysis

"$PYTHON" -m patchdec_pipeline audit-profile \
  --input "$LITE" --full "$FULL" \
  --report /home/jiang/projects/patchdec/runs/cjson_lite_audit.json

# 原生验证作用于 Full 对应的原始完整模块/ELF/context，绝不把 Lite 交给 verifier。
export PATH="/usr/lib/llvm-18/bin:$PATH"
"$PYTHON" scripts/upgrade_dataset.py audit --input "$FULL" --verify-native \
  --report /home/jiang/projects/patchdec/runs/cjson_full_native_audit.json
```

分析使用本地真实 tokenizer.json，记录其 SHA256，add_special_tokens=False；缺失直接报错，不用字符数估算 token。report.json 输出 mean/median/p90/p95/p99/max、按优化等级及项目分组、加权缩减率、属性频率和冲突统计；samples.jsonl 输出每条 before/after/diff 的行数、字符数、token 数及结构检查。样本对应多个编译变体，不能把33条称为33个独立补丁。

## 五类训练数据和实验

```bash
"$PYTHON" scripts/convert_training_sft.py --input "$FULL" \
  --output /home/jiang/projects/patchdec/dataset_cjson_full_sft \
  --tasks all --deduplicate \
  --llvm-cache /home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite
"$PYTHON" scripts/convert_training_sft.py --input "$LITE" \
  --output /home/jiang/projects/patchdec/dataset_cjson_lite_sft \
  --tasks all --deduplicate
```

任务目录：asm_to_patchir、patchir_to_c、asm_to_c、asm_and_patchir_to_c、asm_to_patchir_and_c。未提供 `--tasks all` 时保留历史三个任务默认。根据真实 input/output 完整文本去重，quarantine.json/provenance.json 保存隔离与成员信息。任务内容为完整归一化 ASM pair、全上下文 PIR Diff 和 C Diff；训练器自行设置任务提示及比例。

manifest 的 experiments 描述 Direct、Full/Lite Auxiliary、级联、联合生成和条件生成数据组成。Auxiliary 将 ASM→C 与 ASM→中间表示混合训练，推理直接输出 C，不要求先生成 PIR。LLVM 辅助标签只能从显式传入的原工作缓存读取并核对样本/ASM和 LLVM18 原模块验证证据，不能从 Lite 或16字段伪造；历史捕获版本与 LLVM18 引擎验证证据分开记录。这里提供数据和实验分组，不会自动启动模型训练。

比较实验可将 input 改为 `$LITE/common/asm_to_c/full`、`$LITE/common/asm_to_c/lite` 等同一任务配对子集；配对子集 manifest 标记 profile，不改变16字段。

## 新数据生成选择 Full/Lite

只示范 cjson 小样本；以下命令未自动执行。独立 work/out 避免影响旧产物。

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
export PATH="/usr/lib/llvm-18/bin:$PATH"
export PYTHON=/home/jiang/projects/patchdec/patchdec-dataset/.venv/bin/python

WORK_ROOT=/home/jiang/projects/patchdec/runs/cjson_full_preview \
DATASET_OUT=/home/jiang/projects/patchdec/dataset_cjson_full_preview \
bash scripts/generate_all45.sh \
  --projects cjson --batch-size 1 --batch-processes 1 \
  --global-build-jobs 1 --global-normalize-jobs 1 --global-patchir-jobs 1 \
  --limit-commits 3 --limit-pairs 5 --opts 0,1,2,3 --patchir-profile full

WORK_ROOT=/home/jiang/projects/patchdec/runs/cjson_lite_preview \
DATASET_OUT=/home/jiang/projects/patchdec/dataset_cjson_lite_preview \
bash scripts/generate_all45.sh \
  --projects cjson --batch-size 1 --batch-processes 1 \
  --global-build-jobs 1 --global-normalize-jobs 1 --global-patchir-jobs 1 \
  --limit-commits 3 --limit-pairs 5 --opts 0,1,2,3 --patchir-profile lite
```

Lite 生成先保存独立的 `dataset_cjson_lite_preview.full` Full 归档，再发布 Lite。工作缓存主字段仍为 Full，内部 patchir_lite 记录候选和质量，投影失败不污染 Full。续跑原命令追加 `--resume`；代码或输入变化需要新目录。原有每5项目一批/9进程、Rich 进度、资源上限不变。无需为获得 Lite 再跑一遍历史 C 编译，已有数据优先使用上面的离线命令。

## 回归测试

```bash
export PATH="/usr/lib/llvm-18/bin:$PATH"
.venv/bin/python -m pytest -q tests integration_tests
.venv/bin/python -m pytest -q tests/test_lite.py tests/test_lite_review.py \
  tests/test_lite_tasks.py tests/test_lite_analysis.py \
  integration_tests/test_project_dataset.py integration_tests/test_lite_profile_entry.py
# 已有 SetNumberHelper O0～O3 编译产物的额外投影，无需编译：
.venv/bin/python -m patchdec_pipeline project-patchir \
  --input output/v1.1-cjson-smoke-data --out output/lite_setnumber_preview \
  --jobs 4 --batch-size 4
```

实际33条及额外4条结果见 [逐样本回归报告](reports/patchir-lite33.md)。本次未启动45项目全量编译。
