# 1.1 操作指南

本页为当前接口。保留原源码 AST 归一化和 PatchIR 核心算法，真实完整编译单元固定 Clang/LLVM 18。统一 `elf-intel-v1.1` 汇编协议，归一化缓存 `captured-context-paired-v3.3.0`，最终 `patchdec-training-minimal-v2`。旧缓存不可直接作为新版结果使用。

## 环境

以下命令均在此机器执行；输出目录必须是新目录。安装依赖不会生成数据。

```bash
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
export PATH="/usr/lib/llvm-18/bin:$PATH"
export PYTHON=/home/jiang/projects/patchdec/patchdec-dataset/.venv/bin/python
"$PYTHON" -m pip install -e /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
# build/PatchIR.so 必须由 LLVM 18 构建；已有已验证的插件可直接使用。
cmake -S . -B build -DLLVM_DIR=/usr/lib/llvm-18/lib/cmake/llvm
cmake --build build -j 4
```

需要 clang-18、clang++-18（或同目录 clang++）、llc-18、opt-18、llvm-objdump-18、clang-format-18、libclang18、readelf 和各项目自身构建依赖。预检会拒绝非18工具链。上游构建器位于相邻 `patchdec-dataset`，其 build.py 也已修改，不能只复制本目录而保留旧构建器。共享汇编适配器支持源码目录或 editable 安装。

## cjson 小规模试运行：O0～O3

```bash
WORK_ROOT=/home/jiang/projects/patchdec/runs/cjson_v11_preview \
DATASET_OUT=/home/jiang/projects/patchdec/dataset_cjson_v11_preview \
bash scripts/generate_all45.sh \
  --projects cjson --batch-size 1 --batch-processes 1 \
  --global-build-jobs 1 --global-normalize-jobs 1 --global-patchir-jobs 1 \
  --limit-commits 3 --limit-pairs 5 --opts 0,1,2,3
```

`--limit-commits` 限制每项目新挖掘的 commit，`--limit-pairs` 限制每批构建的函数对，并非保证最终样本数；质量门控可能拒绝样本。若希望更多示例，使用新的 work/out 目录，将上限改为20和30。不要用全量正式目录做试运行。

终端默认 Rich 实时显示批次/阶段进度，非交互日志可用 `--no-progress`。可加 `--dry-run` 只读检查冻结计划。

## 已有产物升级：不重新编译历史项目

```bash
"$PYTHON" scripts/upgrade_dataset.py upgrade \
  --old-work-root /home/jiang/projects/patchdec/runs/cjson_more \
  --work-root /home/jiang/projects/patchdec/runs/cjson_more_v11_upgrade \
  --out /home/jiang/projects/patchdec/dataset_cjson_more_v11 \
  --require-cached-patchir \
  --assembly-format compact --assembly-data-mode referenced-constants
```

必须保存完整 Clang18 ELF、LLVM IR、上下文、归一化输出和对应 PatchIR 缓存。升级验证原始哈希、工具链、函数映射、插件/视图和源码身份，重新提取汇编、检查可观测性/冲突及全局划分。`--require-cached-patchir` 要求复用已验证的 PatchIR，缺失则失败；去掉该参数允许重新运行 PatchIR，但仍不调用历史 C 编译。默认也尝试重新判断旧隔离样本。Clang14 产物被拒绝。

升级中断后原命令加 `--resume`；重试失败项加 `--resume --retry-failed`，若已有最终输出，应换新的 `--out` 目录。旧 work 不修改。

## 45 项目：每批5个、9批并行

```bash
WORK_ROOT=/home/jiang/projects/patchdec/runs/clang18_v11_all45 \
DATASET_OUT=/home/jiang/projects/patchdec/dataset_clang18_v11 \
GLOBAL_BUILD_JOBS=9 GLOBAL_NORMALIZE_JOBS=9 GLOBAL_PATCHIR_JOBS=9 \
bash scripts/generate_all45.sh
```

自动扫描 `/home/jiang/projects/patchdec/git-histories` 的仓库。当前预检为45项目/9批；仓库数变化时自动重新分批。每批独立 workspace/缓存/日志。全局三种 worker 各上限9，每个 worker 内构建任务1，避免9批再各自无限扩展。按机器资源降低上述环境变量即可。

以下恢复命令必须沿用同一计划、参数及代码版本：

```bash
bash scripts/generate_all45.sh --resume
# 重试失败构建/被拒绝归一化项；使用新最终输出，保留旧发布结果：
DATASET_OUT=/home/jiang/projects/patchdec/dataset_clang18_v11_retry \
bash scripts/generate_all45.sh --resume --retry-failed
```

默认 work/out 即上述全量路径；若首次使用自定义 WORK_ROOT，恢复时也必须设置相同值。失败重试创建 `attempt-NNN` 下游目录，复用可验证的成功归一化缓存；该重试流程会重新运行本次下游 PatchIR。普通恢复、全局合并不会重复生成已完成 PatchIR。代码、工具或输入变更须建新 work，或使用独立升级命令。

## 统计、合并、审计

```bash
"$PYTHON" scripts/upgrade_dataset.py stats \
  --cache /home/jiang/projects/patchdec/runs/clang18_v11_all45/global.sqlite
cat /home/jiang/projects/patchdec/runs/clang18_v11_all45/workflow-report.json

# 两个独立生成任务的工作缓存全局合并；只重做门控/去重/划分/导出：
"$PYTHON" scripts/upgrade_dataset.py merge \
  --inputs /home/jiang/projects/patchdec/runs/cjson_v11_preview/batch-01/normalized \
           /home/jiang/projects/patchdec/runs/cjson_more_v11_upgrade/batch-01/normalized \
  --caches /home/jiang/projects/patchdec/runs/cjson_v11_preview/global.sqlite \
           /home/jiang/projects/patchdec/runs/cjson_more_v11_upgrade/merged.sqlite \
  --cache /home/jiang/projects/patchdec/runs/v11_merged.sqlite \
  --out /home/jiang/projects/patchdec/dataset_v11_merged

"$PYTHON" scripts/upgrade_dataset.py audit \
  --input /home/jiang/projects/patchdec/dataset_clang18_v11 \
  --verify-native \
  --cache /home/jiang/projects/patchdec/runs/clang18_v11_all45/global.sqlite \
  --report /home/jiang/projects/patchdec/runs/clang18_v11_all45/audit-v11.json
```

升级任务的缓存名为 `merged.sqlite`，生成任务为 `global.sqlite`。merge 的 inputs 应包括所有相关批次 normalized 目录（重试取最新 attempt 下目录），caches 使用对应工作缓存。audit 不加 `--verify-native` 时只验证最终16字段、哈希、补丁回放和任务冲突；加该参数重新核验原始 Clang18 ELF/IR/上下文并重渲染汇编，不重新编译，也不声称重跑所有 PatchIR 变换。相同 patch 的优化等级统一划分；冲突检查覆盖 ASM→C、ASM→PatchIR、PatchIR→C。

## 人工检查与 token 对照

```bash
# 跨三个划分抽取首条真实样本；保存完整16字段：
jq -s '.[0]' /home/jiang/projects/patchdec/dataset_cjson_v11_preview/{train,validation,test}.jsonl \
  > /tmp/cjson-v11-sample.json
jq -r '.assembly_raw_before, "--- normalized ---", .assembly_normalized_before' /tmp/cjson-v11-sample.json
jq -r '.source_normalized_diff, .patchir_before, .patchir_after, .patchir_diff' /tmp/cjson-v11-sample.json

# 与同 sample_id 的旧数据比较；需要本地 tokenizer 及 tokenizers 包：
.venv/bin/python scripts/compare_assembly_formats.py \
  --old-input /home/jiang/projects/patchdec/runs/cjson_more/batch-01/normalized \
  --new-input output/v1.1-cjson-upgraded-data \
  --tokenizer /home/jiang/share/model/Qwen2.5-Coder-14B/tokenizer.json \
  --out /tmp/cjson-v11-token-comparison
```

对照脚本要求旧目录同样有 train/validation/test.jsonl，可直接用旧 normalized 导出。报告和逐条 `.old.asm/.new.asm` 写入 out；out 必须不存在。

## 输出与边界

最终只有16字段：sample_id/project/patch_id/optimization；修改前后原始和归一化源码、源码 diff；修改前后 raw/normalized 汇编；修改前后 PatchIR 和 PatchIR diff。不生成汇编 diff。ELF、IR、映射、结构化汇编、质量报告均留 work。

raw 与 normalized 共享已验证指令记录、局部标签和数据，只在确认的函数符号槽位改名。compact 默认省略地址/机器码；`--assembly-format addressed` 用于对照。`--assembly-data-mode none` 关闭数据展示；默认 referenced-constants 从 ELF 提取真实只读数据。

可变数据、未知范围、GOT 等间接引用不会被猜成常量；保留重定位/失败原因。带重定位的只读对象保留初始化重定位信息，不把占位字节当运行时值。跳转表在能可靠确定范围时提供字节及重定位，未实现通用运行时目标重建。字符串4096字节、一般对象256字节上限；截断显式记录。数据池名称不做跨版本匹配。保守门控意味着不保证每个历史补丁都进入最终数据。
