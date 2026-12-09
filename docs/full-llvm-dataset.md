# 完整 LLVM IR 数据集

独立入口 `scripts/generate_llvm_dataset.py`，全项目入口 `scripts/generate_all45_llvm.sh`。
原 PatchIR 数据集入口继续保留。

每条样本仅有以下 15 个字段，顺序固定：

```text
sample_id, project, patch_id, optimization,
source_before, source_after,
source_normalized_before, source_normalized_after, source_normalized_diff,
assembly_raw_before, assembly_raw_after,
assembly_normalized_before, assembly_normalized_after,
llvm_ir_before, llvm_ir_after
```

`llvm_ir_*` 来自历史编译时保存的完整模块 `.ll`，根据上下文捕获 SHA-256 核验，
逐字节读取后以 UTF-8 字符串保存；没有函数裁剪、符号替换、metadata 删除、重新打印、
IR 规范化、PatchIR 转换或额外优化。模块包含原产物的类型、全局变量、函数定义、外部声明、
属性、metadata、target triple 和 datalayout。通过 `opt-18 -passes=verify -disable-output`
检查后才导出，JSON 解码后再编码为 UTF-8 可恢复原文件字节，包括换行。

完整模块对应原始翻译单元，因此可以包含目标函数以外的函数。原编译器根据 `optimization`
执行 O0/O1/O2/O3 后的产物会原样保留；不会恢复编译时已删除的代码或未生成的调试信息。
`source_*` 和 `assembly_*` 延续现有函数级视图，`source_normalized_*` 延续 canonical 源码规范化。

## 生成全部本地项目

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
bash scripts/generate_all45_llvm.sh
```

默认读取 `/home/jiang/projects/patchdec/git-histories` 下全部 45 个本地项目，
每批 5 个项目，最多并行 9 批，生成 O0、O1、O2、O3。`--limit-commits 0 --limit-pairs 0`
不额外限制提交及构建样本数量。仍应用 `configs/projects.yaml` 的挖掘范围/大小限制、
构建与归一化成功条件，以及原有全局源码、汇编重复/冲突/跨划分隔离规则。
完全跳过 PatchIR 生成和质量筛选，不需要 `PatchIR.so`。

结果目录：`/home/jiang/projects/patchdec/dataset_clang18_full_llvm`，仅含
`train.jsonl`、`validation.jsonl`、`test.jsonl` 和 `manifest.json`。
工作目录：`/home/jiang/projects/patchdec/runs/clang18_full_llvm_all45`，保留编译产物、
上下文、日志、归一化缓存和全局索引。manifest 记录计数、拒绝原因示例和全局过滤统计。
完整模块缺失、哈希不符或 verifier 失败的样本会拒绝，全部无效时不会发布空数据集。

只检查环境和生成计划（不启动构建）：

```bash
bash scripts/generate_all45_llvm.sh --dry-run
```

中断后使用相同命令和路径续跑（不要复用旧 PatchIR 生成任务的工作目录）：

```bash
bash scripts/generate_all45_llvm.sh --resume
```

已成功发布的输出不覆盖；若需重试构建失败的样本，保留工作目录并换一个输出目录：

```bash
DATASET_OUT=/home/jiang/projects/patchdec/dataset_clang18_full_llvm_retry \
  bash scripts/generate_all45_llvm.sh --resume --retry-failed
```

可通过 `PATCHDEC_ROOT`、`GIT_ROOT`、`BASE_CONFIG`、`WORK_ROOT`、`DATASET_OUT`、`PYTHON`
覆盖默认路径，通过 `GLOBAL_BUILD_JOBS`、`GLOBAL_NORMALIZE_JOBS` 调整全局并发。
其他参数追加到启动脚本末尾，例如 `--projects cjson --opts 0,2 --batch-processes 1`。

## 保存为 .ll 并执行 pass

以下示例提取训练集第一条样本；二进制写入可避免平台换行转换：

```bash
/home/jiang/projects/patchdec/patchdec-dataset/.venv/bin/python - <<'PY'
import json
from pathlib import Path
root = Path('/home/jiang/projects/patchdec/dataset_clang18_full_llvm')
with (root / 'train.jsonl').open(encoding='utf-8') as stream:
    row = json.loads(next(stream))
for side in ('before', 'after'):
    (root / (side + '.ll')).write_bytes(row['llvm_ir_' + side].encode('utf-8'))
PY
opt-18 -passes='verify,instcombine' -S \
  /home/jiang/projects/patchdec/dataset_clang18_full_llvm/before.ll \
  -o /home/jiang/projects/patchdec/dataset_clang18_full_llvm/before.instcombine.ll
```

模块格式对应 LLVM18，后续 pass 使用兼容的 LLVM 工具链。

## 编译阶段源码树变化后续跑

并发参数可在续跑时修改，但任务还冻结了整棵实现源码树的哈希。其他开发任务新增或修改
Python 文件，也会触发 `code_sha256` 不一致。若确认接受当前代码，且任务尚未导出 raw 数据
或进入归一化，可显式采用当前代码并继续使用现有编译缓存：

```bash
GLOBAL_BUILD_JOBS=32 GLOBAL_NORMALIZE_JOBS=16 \
  bash scripts/generate_all45_llvm.sh --resume --resume-build-code-change \
  --build-jobs 4 --normalize-jobs 2
```

此选项仅在 LLVM-only 模式生效，只允许 `code_sha256` 一项变化；项目 refs、工具及配置
变化仍拒绝。已存在 raw 导出、归一化缓存或下游全局缓存时也拒绝。已完成 setup 的文件哈希
必须有效。旧任务配置保存在工作目录 `code-resume-history.json`，最终 manifest 的 provenance
也保留该历史。它表示显式接受一次代码版本变化，并不宣称新旧代码等价；已缓存编译结果
继续受原编译指纹、后续捕获审计、完整 IR 哈希及 verifier 检查约束。
