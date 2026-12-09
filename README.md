# PatchDec–PatchIR 1.1

简洁地址独立实验视图：见 [协议与执行命令](docs/compact-address.md) 和 [33条四版本对比](docs/reports/compact-address-33.md)。Full、Lite V1、Lite V2 保持冻结。
新增：[独立 PatchIR-Lite V2 实验视图](docs/patchir-lite-v2.md)：Full/V1 冻结，五条规则独立开关，真实 DataLayout 地址查询、规则化验证与三方消融报告。[真实33条回归](docs/reports/patchir-lite-v2-33.md)。

新增：[PatchIR-Lite 使用与命令](docs/patchir-lite.md)。Full 默认不变；已有16字段数据可离线投影，支持五类训练任务和真实 tokenizer 对比。[33条逐样本回归](docs/reports/patchir-lite33.md)。

最新修复：[33条真实样本最小源码 Diff 与任务质量指南](docs/quality33-update.md)。C Diff **235→137**，源码/汇编文本和16字段不变；支持按受影响函数刷新PatchIR、任务级可选去重及源码端点关联划分。[逐样本回归报告](docs/reports/quality33-report.md)。

新增：[上下文匹配、AST 源码 Diff 与无编译缓存刷新](docs/context-matching.md)。保留当前汇编及16字段，改进重复内联块/PHI身份；使用 `upgrade_dataset.py refresh` 强制更新 PatchIR，避免复用旧匹配结果。实际回归见 [匹配改进验证报告](docs/context-matching-validation.md)。

当前入口：**[1.1 完整操作指南](docs/batched-generation-v11.md)**，包括简洁 Intel 汇编、真实 ELF 常量、旧产物升级、并行/恢复/重试及审计。**[验证报告与修改清单](docs/v1.1-validation.md)**。以下早期 1.0 说明包含 Clang 14 历史迁移示例，不适用于新的 Clang 18 数据生成。

早期功能：本地 Git 项目分批并行、Clang 18 固定工具链、进度条和精简训练导出，见 [批量生成指南](docs/batched-generation.md)。启动入口：`bash scripts/generate_all45.sh`。

面向真实 C 语言函数级历史补丁的完整预处理与中间表示训练数据流水线。

- **PatchDec 前端：V3.2.3**（原代码完整随项目提供）。历史版本配对、完整目标函数汇编、C 源码 AST 绑定归一化、编译上下文回放与 LLVM IR 一致性检查。默认 `function-only`，不生成汇编 Diff。
- **PatchIR 后端：你提供的 PatchIR-0.2**（LLVM 18 C++ 插件、Python 对齐算法、原测试和样例完整保留）。SROA/mem2reg、表达式与 CFG 规范化、基于 CFG/Def-Use/MemorySSA 的跨版本 SSA 和块对应、PHI 处理、完整函数模型视图。
- **集成层：1.0**（新增 `patchdec_pipeline`）。直接消费 V3.2.3 导出，校验完整历史 IR 模块哈希，选择目标函数进行跨版本匹配，将已知符号与 C/ASM 统一，保留原标签和原 IR，输出 PatchIR、共同实验样本、质量报告及 SFT 文件。

> 重要：上传的 PatchIR-0.2 和既有 PatchDec V3.2.3 压缩包均不包含 `python -m patchdec` 的历史项目 clone/mine/build/export 主模块及真实项目配置。它们仍需来自你现有的 `patchdec-dataset` 仓库。这里打包了所有可获得的归一化、上下文捕获、PatchIR、审计和训练转换代码，并提供调用原始构建器的统一脚本。已有 Batch1 无需重新挖掘、编译或执行 V3.2.3 stats。不要用缺少完整模块的函数 IR 片段冒充 `.ll`。

## 1. 数据流与研究任务

```mermaid
flowchart TD
    A[历史 Git 项目] --> B[原 PatchDec clone / mine / build / export]
    B --> C[V3.1 .o / 完整 .ll / 编译上下文 / 原始 JSONL]
    C --> D[V3.2.3 C AST + ASM function-only]
    D --> E[严格导出与全局冲突检查]
    C --> F[核验历史 .ll SHA256]
    E --> G[PatchIR-0.2 规范化与联合 SSA/CFG 匹配]
    F --> G
    G --> H[验证完整 LLVM 模块 + 共享符号 + 全上下文 Diff]
    H --> I[baseline / augmented / common]
    I --> J[Alpaca SFT + token 统计 + 审计]
```

模型输入始终为两份完整汇编，不使用汇编 Diff。默认目标为完整函数上下文 C Diff。PatchIR 是中间监督，而非 ASM 输入的来源。原始源码、映射、原始 IR、编译元数据均不得作为 ASM→C 或 ASM→PatchIR 的模型输入。

### 1.1 与之前版本的关系

| 内容 | 本版行为 |
|---|---|
| C 源码归一化、变量/类型/常量规则 | 原 V3.2.3，不重新实现、不降低门槛 |
| ASM | 原 V3.2.3 function-only，原始指令序列与非函数操作数不变 |
| IR 编译产物 | 原 Clang 14 构建时保存的完整模块，不重新编译历史项目 |
| 基线 IR Diff | 保留 `llvm_ir_normalized_diff` |
| PatchIR | 原 v0.2 算法；集成入口只对目标函数建立跨版本名称/布局对应，完整模块仍进行原插件变换和验证 |
| 函数名 | 先原始函数名选择两侧，再在模型/函数文本视图上应用 V3.2.3 的 `funcN` 映射 |
| 结构体 | 默认采用原 PatchIR 结构布局/字节偏移模型视图；不强行把所有类型映射为 C 的 `typeN` |
| 数据/字符串 | 原 v0.2 可显示经 LLVM 判断符合条件的不可变字节常量；不猜测无定义外部数据 |
| 新增或删除 SSA | 原 v0.2 稳定编号/新名称处理，避免后续编号连续漂移 |
| LLVM 验证 | 原始、规范化、重命名及布局调整后的完整模块由 `opt-18` 验证 |
| 汇编 Diff | 不生成、不使用。原 v0.2 历史脚本仍归档，勿用于新流水线 |

### 1.2 PatchIR 模型视图的语义边界

默认 `--view model` 复用 v0.2 原有的模型投影：结构体按布局表达、常量 GEP 可转换成 `addr(base, byte_offset)`，符合条件的字符串可显示为 `const.bytes(...)`，可省略部分 metadata、普通 align、noundef、tail hint、attribute group 等，标准断言的源文件路径可能被投影为 `<source-file>`。默认不启用额外诊断整数/行号隐藏。该投影并非 LLVM 方言，**不能将 PatchIR 文本直接交给 `llvm-as`、`opt`、`lli` 或宣称与原始 IR 完全等价**。

`--view native` 选择原 LLVM 指令函数文本，仍在投影层共享全局符号映射，仍缺完整模块上下文，并且原插件变换已经发生。`--raw` 则使用 v0.2 raw pipeline，跳过 SSA 提升与部分化简（不等于原始字节不变）。不同 view/raw 配置必须使用不同缓存、导出目录；不要混用标签。

完整 `.pir` 模块才是 verifier 的对象。LLVM verifier 只验证 LLVM IR 合法性（类型、SSA、CFG、PHI 等），不是通用等价性证明。SSA 对应是匹配推断，短 Diff 不证明语义等价。原生 `.pir` 保存原符号名，模型视图共享的函数名是文本投影；不会声称重命名后的函数片段是可执行模块。函数内部本地变量名仍使用原 v0.2 的 `aN`、`rN`、`vN_M`、`new_*` 等命名体系。

## 2. 目录结构

```text
PatchDec-PatchIR-1.0/
├── CMakeLists.txt
├── cpp/                            # 原 PatchIR LLVM 18 pass
├── patchir/                        # 原 PatchIR Python 工具和对齐算法
├── patchdec_pipeline/
│   ├── __main__.py                 # build / export / stats / audit / tokens
│   ├── common.py                   # 协议、哈希、全上下文 Diff、符号投影
│   ├── augment.py                  # 历史完整 IR、原插件、目标函数对齐
│   ├── store.py                    # SQLite、全局冲突检查、断点续跑
│   ├── export.py                   # 公平对照共同样本 + 多任务 SFT
│   ├── audit.py                    # 导出、重建、划分和可选 verifier 审计
│   └── tokens.py                   # 指定 tokenizer 的长度统计
├── scripts/
│   ├── run_preprocessing.sh        # 调用原项目的各阶段
│   ├── test_native.sh              # 两套原生测试入口
│   ├── patchdec_v323/              # 完整原 V3.2.3 及 V3.1 上下文工具
│   └── ...                         # 原 v0.2 历史工具，供复现
├── configs/                       # 配置示例
├── integration_tests/             # 新集成测试
├── tests/                         # 原 v0.2 回归与真实案例 IR fixture
├── examples/
├── docs/                          # 原 PatchIR 文档与原 README
├── TEST_RESULTS.json
└── README.md
```

不会打包你旧的机器专用 `build/` 和 `.so`。须在服务器重新构建插件。保留原 v0.2 历史 Expat 评估报告，其中的历史实验数字不是当前集成版的结果。

## 3. 安装环境

建议 Ubuntu 24.04，Python ≥3.10，CMake ≥3.20，C++17。保留 Clang/LLVM 14 和 LLVM 18 两套工具，不要切换全局默认版本：

```bash
sudo apt update
sudo apt install -y \
    build-essential cmake ninja-build git pkg-config jq diffutils binutils \
    clang-14 llvm-14 clang-format-14 libclang-14-dev \
    clang-18 llvm-18 llvm-18-dev llvm-18-tools

# 若发行版镜像没有 LLVM 18 软件包，使用该发行版匹配的 LLVM 18 软件源；
# 不能用 LLVM 14/19 替代此插件的 LLVM 18 ABI。
clang-14 --version
llvm-objdump-14 --version
clang-18 --version
opt-18 --version
llvm-config-18 --version

# 在新项目根目录
python -m pip install pyyaml
# 仅 token 统计需要；从本地已下载的 tokenizer 读取，不自动执行远程代码
python -m pip install transformers
# 可选，安装 Python CLI（插件仍须独立编译）
python -m pip install -e .

cmake -S . -B build \
    -DLLVM_DIR="$(llvm-config-18 --cmakedir)" \
    -DCMAKE_BUILD_TYPE=Release
cmake --build build -j8
```

`libclang` 自动定位失败时，V3.2.3 stats 可指定 `--libclang /usr/lib/llvm-14/lib/libclang.so.1`（以实际安装路径为准）。旧 v0.2 的源码变量语法工具若要单独运行，依赖见 `scripts/requirements-source.txt`；新集成流水线不用它们。

Clang 14 生成的 typed-pointer IR 由 LLVM 18 读取时可能升级为 opaque pointers (`ptr`)。不修改原始文件。若 LLVM 18 拒绝某些旧 IR、属性或 intrinsic，则明确记录失败，不从片段猜测声明、不重新编译和混入不同版本数据。先执行后面的兼容性测试。

## 4. 测试与最小试运行

```bash
# 不依赖 LLVM 插件的 Python 测试，以及可用时的 LLVM 18 集成测试
python -m unittest discover -s integration_tests -v

# 原 v0.2 真实 IR 回归测试 + 新增测试，确保 opt/clang/lli 指向 18
bash scripts/test_native.sh

# 单个 IR 函数的原生 PatchIR 操作
python -m patchir --opt opt-18 --plugin build/PatchIR.so \
    function-diff examples/before.ll examples/after.ll \
    -o output/example.diff --audit-dir output/example_audit
```

原生测试必须由用户服务器执行；本包制作环境只有 Clang 17、没有 `opt-18` 和 LLVM 18 开发库，因此此次本地未重新构建或运行 C++ 插件。`TEST_RESULTS.json` 记录本次真实执行的集成测试与跳过测试。旧工具包测试日志不能替代本次原生验证。

## 5. 已有 Batch1：直接开始（推荐）

你目前已有 4,538 对 / 12,060 条 V3.2.3 合格数据。假设新工程解压至：

```bash
export PD=/home/jiang/projects/patchdec/patchdec-dataset
export PIR=/home/jiang/projects/patchdec/PatchDec-PatchIR-1.0
cd "$PIR"
```

先核查 V3.2.3 原导出及实际字段：

```bash
jq '{version,unique_pairs,variants,quarantine_rows}' \
  "$PD/data/dataset_patch323_batch1_normalized/manifest.json"
head -n1 "$PD/data/dataset_patch323_batch1_normalized/train.jsonl" | \
  jq '{sample_id, function_name, optimization, module_ir_before: .metadata.module_ir_before, module_ir_after: .metadata.module_ir_after, function_symbol_mapping, normalization_context_used}'

# 原 V3.2.3 深度审计，可直接调用随包脚本
(cd "$PD" && python "$PIR/scripts/patchdec_v323/audit_export_v323.py" \
  --inputs data/dataset_patch323_batch1_normalized --deep \
  --objdump llvm-objdump-14 --report data/v323_batch1_deep_audit.json)
```

### 5.1 各项目/优化等级先抽样

默认只读取 `train.jsonl`、`validation.jsonl`、`test.jsonl`，严格拒绝 `include_uncertain` 导出。pilot 按项目、优化等级和 sample_id 确定性抽样，先对全部输入进行全局冲突检查。注意每组最多 10 条编译变体而非 10 对源码；不会偏向仅 O0。`--limit-per-project-opt` 只用于 pilot。保存完整审计文件会占用较大磁盘，建议只用于 pilot。

```bash
mkdir -p "$PD/data/patchir" "$PD/data/patchir/scratch"
python -m patchdec_pipeline build \
    --inputs "$PD/data/dataset_patch323_batch1_normalized" \
    --unit-root "$PD" \
    --cache "$PD/data/patchir/batch1_pilot.sqlite" \
    --plugin "$PIR/build/PatchIR.so" --opt opt-18 \
    --limit-per-project-opt 10 \
    --view model --jobs 4 --timeout 300 --max-module-mb 64 \
    --scratch "$PD/data/patchir/scratch" \
    --audit-dir "$PD/data/patchir/batch1_pilot_audit"

python -m patchdec_pipeline stats --cache "$PD/data/patchir/batch1_pilot.sqlite"
python -m patchdec_pipeline export \
    --cache "$PD/data/patchir/batch1_pilot.sqlite" \
    --out "$PD/data/patchir/batch1_pilot"
python -m patchdec_pipeline audit \
    --input "$PD/data/patchir/batch1_pilot" \
    --verify-native --opt opt-18 \
    --report "$PD/data/patchir/batch1_pilot_report.json"
```

`--verify-native` 需要构建时提供 `--audit-dir`，它重新校验原始模块和保存的完整 `.pir`，检查哈希并根据分析 JSON 重建投影文本。无 `--audit-dir` 的全量构建使用不带 `--verify-native` 的快速审计（仍检查已保存的质量记录、Diff 重建、SFT 字段和全局划分）。

若失败较多先看：

```bash
jq '{statuses,global_blocks,failed_examples,distribution}' \
    "$PD/data/patchir/batch1_pilot.sqlite.report.json"
jq '.comparison' "$PD/data/patchir/batch1_pilot/manifest.json"
```

### 5.2 全量 Batch1

```bash
python -m patchdec_pipeline build \
    --inputs "$PD/data/dataset_patch323_batch1_normalized" \
    --unit-root "$PD" \
    --cache "$PD/data/patchir/batch1.sqlite" \
    --plugin "$PIR/build/PatchIR.so" --opt opt-18 \
    --view model --jobs 8 --timeout 300 --max-module-mb 64 \
    --scratch "$PD/data/patchir/scratch"
python -m patchdec_pipeline export \
    --cache "$PD/data/patchir/batch1.sqlite" \
    --out "$PD/data/patchir/batch1"
python -m patchdec_pipeline audit \
    --input "$PD/data/patchir/batch1" \
    --report "$PD/data/patchir/batch1_report.json"
```

不建议直接使用 32 个并发 PatchIR worker。每个样本包含两份完整 `.ll`，原插件仍分析整个模块，并输出临时完整模块与分析 JSON，耗费内存和磁盘。先用 4~8 worker 观测峰值，再调整。`--jobs` 仅控制同时处理的样本数，可以在 resume 时改变。不要多个进程共用同一个 pipeline SQLite；建议在 SSD 上存放 cache/scratch。生产运行默认不保存原生 audit 全量文件（原始 IR 仍在原项目）。

### 5.3 断点续跑与路径迁移

在完全相同的 build 命令末尾添加 `--resume`。每条样本结果独立提交到 SQLite；代码、输入 JSONL SHA256、插件哈希、opt 版本、投影及模块路径配置必须一致。失败可再加 `--retry-failed`；更改 timeout、插件、路径映射等配置须使用新缓存。索引阶段未完整提交则需删除仅该未完成的新缓存后重建索引，不影响 V3.2.3。不同输出目录之间不会覆盖。

如果原模块的绝对路径已移动，可在首次 build 加：

```bash
--unit-path-map /home/jiang/projects/patchdec/patchdec-dataset=/new/path/patchdec-dataset
```

可重复指定，最长路径组件前缀优先。原模块 SHA256 仍必须匹配 V3.2.3 的 `normalization_context_used.{before,after}.ir_sha256`。`--unit-root` 只用于解析相对路径。模块哈希不匹配立即隔离，不能通过修改历史哈希绕过验证。

## 6. 从原始项目开始（Batch2、3、4 等）

现有历史构建器位于 `$PD`，真实项目分组和配置必须使用你的实际分组，不在本包猜测或硬编码 Batch2~4 项目。保留同一个历史构建配置和 workspace 直到导出完毕。

如果从未创建 V3.1 workspace，可用已随包提供的上下文工具 `setup`，它依赖原项目基础配置和已经 clone 的 git histories（以下路径按实际情况修改；已有 workspace 不要再次 setup）：

```bash
cd "$PD"
python "$PIR/scripts/patchdec_v323/patchdec_context_v31.py" setup \
  --config configs/projects.yaml \
  --git-root /path/to/git-histories \
  --root workspace_v31_new \
  --out-config configs/projects_v31_new.yaml \
  --real-clang clang-14
```

实际参数说明以 `--help` 为准。该步骤会建立 clang wrapper 及上下文存储，并保留原完整编译单元。V3.1 捕获工具详见 `scripts/patchdec_v323/patchdec_context_v31.py` 和 `docs/PatchDec-V3.1-README.md`。

### 6.1 使用统一脚本按阶段运行

```bash
export PATCHDEC_ROOT="$PD"
export CONFIG=configs/projects_v31_fixed.yaml
export WORKSPACE=workspace_v31
export CONTEXT_STORE="$WORKSPACE/cache/contexts_v31"
export JOBS=16

# Batch1 示例；已有 Batch1 不需执行
export BATCH=1 PROJECTS=cjson,libgit2,lz4
bash "$PIR/scripts/run_preprocessing.sh" mine build export-raw audit-raw stats export audit

# Batch2 示例：把 PROJECTS 替换为已配置的真实 Batch2 项目
export BATCH=2 PROJECTS=zlib,zstd,libpng,libwebp,mbedtls,pcre2
bash "$PIR/scripts/run_preprocessing.sh" mine build export-raw audit-raw stats export audit
```

可选 `clone` 仅当尚未 clone 时使用；已经编译好的批次从 `export-raw` 开始；已经原始导出的批次从 `audit-raw stats export audit` 开始；已经 V3.2.3 导出的批次直接使用第 5 节。指定独立 workspace 时必须同时指定对应的 `CONFIG` 和 `CONTEXT_STORE`。不要在同一个 workspace 并行启动多个原始 builder。`RAW`、`CACHE`、`NORMALIZED` 环境变量可覆盖默认路径，切换 BATCH 时不要遗留旧路径覆盖。

### 6.2 手动命令（以 Batch3 为例）

```bash
cd "$PD"
BATCH=3
PROJECTS='expat,jansson,json-c,libxml2,libarchive,libevent,libjpeg-turbo' # 按实际配置修改
python -m patchdec --config configs/projects_v31_fixed.yaml --root workspace_v31 mine --projects "$PROJECTS"
python -m patchdec --config configs/projects_v31_fixed.yaml --root workspace_v31 build --projects "$PROJECTS" \
    --opts 0,1,2,3 --jobs 16 --allow-build-scripts
python -m patchdec --config configs/projects_v31_fixed.yaml --root workspace_v31 export --projects "$PROJECTS" \
    --opts 0,1,2,3 --out "data/dataset_patch31_batch${BATCH}"
python "$PIR/scripts/patchdec_v323/patchdec_context_v31.py" audit \
    --inputs "data/dataset_patch31_batch${BATCH}" --store workspace_v31/cache/contexts_v31 --deep
python "$PIR/scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py" stats \
    --inputs "data/dataset_patch31_batch${BATCH}" --context-store workspace_v31/cache/contexts_v31 \
    --cache "data/normalization/v323_batch${BATCH}.sqlite" \
    --clang clang-14 --clang-format clang-format-14 --objdump llvm-objdump-14 \
    --jobs 16 --allow-stdlib --verify-ir --symbol-mode variant-local --assembly-mode function-only
python "$PIR/scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py" export \
    --cache "data/normalization/v323_batch${BATCH}.sqlite" --require-units \
    --out "data/dataset_patch323_batch${BATCH}_normalized"
```

不使用 `--include-uncertain` 或 `--all-train`。不要对正式集合添加 `--require-consistent`，不同优化变体允许不同函数编号。原始源码归一化的失败/隔离数据仍在其原目录保存，不在本版重新放宽。

## 7. 四批全局整合（正式数据集推荐）

在所有 V3.2.3 批次完成后，**直接读取四批导出**，不重新执行历史 build 或 AST stats。新缓存需要重新计算 PatchIR（本版未实现跨缓存结果复用）。

```bash
cd "$PIR"
python -m patchdec_pipeline build \
  --inputs "$PD/data/dataset_patch323_batch1_normalized" \
           "$PD/data/dataset_patch323_batch2_normalized" \
           "$PD/data/dataset_patch323_batch3_normalized" \
           "$PD/data/dataset_patch323_batch4_normalized" \
  --unit-root "$PD" --cache "$PD/data/patchir/all_batches.sqlite" \
  --plugin "$PIR/build/PatchIR.so" --opt opt-18 \
  --view model --jobs 8 --timeout 300 --max-module-mb 64 \
  --scratch "$PD/data/patchir/scratch"
python -m patchdec_pipeline export --cache "$PD/data/patchir/all_batches.sqlite" \
  --out "$PD/data/patchir/all_batches"
python -m patchdec_pipeline audit --input "$PD/data/patchir/all_batches" \
  --report "$PD/data/patchir/all_batches_audit.json"
```

全局索引保持原 split 不变，隔离同补丁组跨 split、精确原源码端点跨 split（较保守，可能隔离相同的短函数）、相同 ASM 输入不同 C 标签、相同 ASM 输入跨 split。相同 sample_id 同 split 同内容只保留一次；同 ID 不同内容或 split 为硬错误，需要修复输入。不同 sample_id 的同输入同标签同 split 保留（可能来自不同优化级，便于分析覆盖，若要独立样本加权，训练时应按 pair 权重或另行精确去重）。不声称能够检测所有近似克隆、项目间移植代码或语义等价样本。若需要项目级 held-out split，应在原始数据生成阶段另行定义并统一构建，不能混淆现有随机 split 的实验结果。

## 8. IR 处理实现细节

### 8.1 每条记录的实际输入字段

```text
metadata.module_ir_before / metadata.module_ir_after
normalization_context_used.before.ir_sha256 / after.ir_sha256
function_name
function_symbol_mapping
identifier_mapping.before.context_aliases / after.context_aliases
source_canonical_before / after / diff
assembly_normalized_before / after
llvm_ir_normalized_before / after / diff
normalization_quality
```

首先逐侧复制历史 `.ll` 到临时目录，验证复制内容 SHA256，与原捕获模块一致后再运行 LLVM。检查两侧 `target triple`、`target datalayout` 的记录一致。通过原始函数名明确选择目标函数，不使用第一条 `define` 猜测，不重新编译 C 或将源代码注入 IR 输入。

### 8.2 PatchIR 原算法保留

1. 解析完整 LLVM 模块，LLVM verifier 检查；默认 SROA/mem2reg 提升局部内存，进行原有表达式、CFG、命名规范化。
2. 使用原 v0.2 LLVM 分析 JSON 中的指令 opcode/type、CFG、支配关系、PHI、Def-Use、MemorySSA 与地址特征。
3. 只对目标函数进行 `align` / `region_layout` / `assess`；其他函数保留各自独立规范化，不跨版本对齐。原 `python -m patchir compare` 接口默认仍全模块对齐。
4. 应用原 `patchir-rename`，保留真实 SSA/PHI 引用。原 v0.2 在同一映射的合法布局候选间择短，不以最短 diff 判断语义。
5. 对已验证的完整模块选择函数，生成原 v0.2 `model_function_text` 或 `function_text`，词法保护字符串并应用共享函数/全局映射（映射后发生冲突则失败）。LLVM intrinsic 保留。对未匹配的 IR 专属全局符号采用 `pir_onlyN`，同 raw spelling 跨侧共享编号仅为文本身份约定，不证明其初始化内容一致。
6. 输出完整函数上下文 Diff，不带 `---/+++/@@`。每行以空格、`-`、`+` 开头。逐侧反向重建验证。完全相同的函数视图以全 context 行记录，并标记 `empty_patchir_with_nonempty_c_patch`，不作为 IR→C 训练样本。

原 v0.2 `function-diff` CLI 对相同函数输出空文件；新集成字段选择保留全 context，兼容严格的双向重建。

### 8.3 独立保存原标签和新字段

```json
{
  "assembly_normalized_before": "...",
  "assembly_normalized_after": "...",
  "source_canonical_diff": "...",
  "llvm_ir_normalized_diff": "...",
  "patchir_before": "...",
  "patchir_after": "...",
  "patchir_diff": "...",
  "patchir_native_before": "...",
  "patchir_native_after": "...",
  "patchir_native_diff": "...",
  "patchir_symbol_mapping": {},
  "patchir_quality": {}
}
```

`patchir_native_*` 是原生 LLVM 函数视图、保留原始全局名称、仍缺完整模块的外部声明；`patchir_*` 是共享符号投影后的模型视图。原字段不覆盖。保存 `--audit-dir` 时可检查完整 `.pir` 和原生名称映射。未经 verifier 重建的 projected text 不称为 executable LLVM IR。

## 9. 输出目录与数据质量

```text
batch1/
├── baseline/{train,validation,test}.jsonl     # 所有通过全局 C/ASM 检查的样本
├── augmented/{train,validation,test}.jsonl    # 已成功执行 PatchIR 的记录，含 IR 隔离候选
├── common/{train,validation,test}.jsonl       # 所有任务共同样本，严格训练集
├── quarantine.jsonl                         # 全局/IR/共同样本隔离原因
├── sft/
│   ├── asm_to_c_all/                         # 最大 ASM→C 样本（含 IR 失败）
│   ├── asm_to_c/                             # 共同样本的公平基线
│   ├── asm_to_llvm_diff/
│   ├── asm_to_patchir/
│   ├── llvm_diff_to_c/
│   ├── patchir_to_c/
│   ├── asm_to_llvm_and_c/
│   ├── asm_to_patchir_and_c/
│   └── dataset_info.json
└── manifest.json
```

每个子目录包含独立 `manifest.json`。注意 **不要把 augmented 当作严格训练集**；原生执行成功不等于模型标签合格。共同样本排除空 IR patch、目标函数存在原 v0.2 unsupported normalization 的报告、以及任何任务中相同输入不同标签或跨 split 输入。基线在原生插件失败时仍可使用已验证 C 标签，不因 PatchIR 构建失败而损失 C 训练数据。`quarantine.jsonl` 含原因和必要的 sample_id；全局隔离行保留原记录，IR 隔离可在 baseline/augmented/cache 查原记录。统计中的质量标记可能重叠。空 IR patch 不证明 before/after 功能等价。

### 9.1 统计差异缩减

```bash
jq '.comparison' "$PD/data/patchir/batch1/manifest.json"
jq '{cohorts,ir_quarantine_reasons,index}' "$PD/data/patchir/batch1/manifest.json"
```

- `same_sample_common.baseline_changed_lines`：共同样本上原 V3.2.3 IR Diff 的加删行数。
- `same_sample_common.unaligned_view_changed_lines`：相同 LLVM 18 变换、相同投影视图、未跨版本对齐的加删行数。
- `same_sample_common.patchir_changed_lines`：最终 PatchIR 加删行数。
- `weighted_reduction_vs_baseline = 1 - sum(PatchIR) / sum(Baseline)`。
- `weighted_reduction_alignment_only = 1 - sum(PatchIR) / sum(Unaligned)`，用于分离 SSA/CFG 对齐收益。
- `by_optimization` 和 `direction`：优化等级分布及改善/持平/增大数量。

同时报告原始总样本、构建成功、IR 质量隔离、共同样本数；不能只报告缩减好的样本。基线 IR 是 LLVM14 typed-pointer 表示，PatchIR 是 LLVM18 模型投影，差异缩减还包含 SSA 提升和投影因素，不应全部归因于 SSA 匹配。建议额外做 `--raw` 和 `--view native` 消融（新 cache）。

### 9.2 查看真实样本

```bash
head -n 1 "$PD/data/patchir/batch1/common/train.jsonl" | jq -r '
  "=== C PATCH ===\n" + .source_canonical_diff +
  "\n=== BASELINE IR ===\n" + .llvm_ir_normalized_diff +
  "\n=== PATCHIR ===\n" + .patchir_diff +
  "\n=== QUALITY ===\n" + (.patchir_quality|tojson)'
```

模型输入只包含 `assembly_normalized_before` 和 `assembly_normalized_after`（以及任务 instruction）。PatchIR 模型视图可能从原 `.ll` 恢复 ASM-only 输入不包含的字符串内容；这会构成不可完全恢复的监督标签，仍须在论文中说明，并可设计 ASM+data 变体，不能宣称纯 ASM 精确恢复所有字符串和所有 C 类型。此版未重新开启 ASM 数据对象归一化，也没有自动附加数据 payload 到 ASM。

## 10. SFT 训练格式与实验设计

| 数据目录 | 模型输入 | 输出 |
|---|---|---|
| `asm_to_c_all` | Before/After ASM | C Patch（最大基线） |
| `asm_to_c` | Before/After ASM | C Patch（共同样本） |
| `asm_to_llvm_diff` | Before/After ASM | 原归一化 IR Patch |
| `asm_to_patchir` | Before/After ASM | PatchIR |
| `llvm_diff_to_c` | 原归一化 IR Patch | C Patch |
| `patchir_to_c` | PatchIR | C Patch |
| `asm_to_llvm_and_c` | Before/After ASM | `[LLVM_IR_PATCH]` + `[C_PATCH]` |
| `asm_to_patchir_and_c` | Before/After ASM | `[PATCHIR]` + `[C_PATCH]` |

每条 JSONL 的 `instruction/input/output` 是 Alpaca 格式；额外 `sample_id/project/patch_id/optimization` 仅用于统计、跟踪和评估，不应拼入 prompt。标记和换行必须完整保留；不要 strip 掉 Diff 行首空格。所有 common 任务使用完全相同的 sample_id/split，便于公平比较直接 C、普通 IR、中间监督 PatchIR。两阶段任务需要分别训练模型；推理时第二阶段使用第一阶段预测 IR，不可直接使用测试集 ground truth PatchIR 报端到端结果。

`dataset_info.json` 已映射 train 文件，LLaMA-Factory 示例（按实际安装版本调整 CLI）：

```yaml
# 仅数据相关配置片段，模型/微调参数自行设置
dataset_dir: /home/jiang/projects/patchdec/patchdec-dataset/data/patchir/batch1/sft
dataset: asm_to_patchir_and_c
# template: 使用目标模型实际模板
# cutoff_len: 按实际 tokenizer 分布选择
```

不要用随机 `val_size` 重新打散同一补丁的多优化变体；验证时使用已有 `validation.jsonl`，最终只用 `test.jsonl`。如需合并两个独立任务进行多任务 SFT，可选择两个 registry 条目，但共同样本重复次数、任务采样率和 token budget 需明确控制。其他训练框架直接读取 Alpaca 字段即可。

## 11. Token 长度统计与训练长度选择

```bash
python -m patchdec_pipeline tokens \
  --input "$PD/data/patchir/batch1/sft/asm_to_patchir_and_c" \
  --tokenizer /path/to/local/model-or-tokenizer \
  --limits 4096 8192 16384 32768 \
  --report "$PD/data/patchir/batch1_tokens.json"
# 若目标 tokenizer 自带 chat template，可额外添加 --chat-template
```

分别输出输入、输出、总 token 数的总和、P50/P90/P95/P99、最大长度和超限数量。默认按简单 instruction/input/output 序列测量，`--chat-template` 用本地 tokenizer 自带模板；与训练框架选择的模板可能不同。不直接截断函数或 PatchIR。若按 token 上限筛选共同样本，应在所有对照任务使用相同 sample_id 集合（例如取每个样本在所有比较任务上的最大总长度），否则对比受长度筛选偏差影响。此版只提供长度统计，不自动更改已发布 split。

## 12. 失败处理与复现实验

| 现象 | 操作 |
|---|---|
| `plugin missing` | 使用 LLVM18 开发库重新 CMake 构建，不使用旧 `.so` |
| `LLVM 18 opt is required` | 明确 `--opt opt-18`，确认插件 ABI |
| `captured IR hash mismatch` | 检查原始 V3.1 `.ll` 文件是否被覆盖，找回对应历史原始文件 |
| `missing module` | 检查 `.metadata.module_ir_*` 与 `--unit-path-map` |
| `target function missing` | 检查完整模块是否含原 `function_name`，不能用其他函数顶替 |
| LLVM 解析/Verifier 失败 | 记录具体 stderr，保留 C/ASM baseline，修正工具兼容性另开缓存 |
| `empty_patchir_with_nonempty_c_patch` | 可能为重构、表达式规范化或投影信息损失，不当作语义等价；不进入共同 IR 集合 |
| 相同 IR 输入不同 C 标签 | 信息不足或表示多义，隔离于严格共同集合；不删除已合格 ASM→C baseline |
| `cache configuration ... changed` | 不复用不同配置/版本缓存，使用新 cache |
| 进程内存过高/磁盘不足 | 减少 jobs，限制模块大小，使用 SSD scratch，不全量保存 audit |

可单独保留原 `patchir` CLI 做消融或调试，详情见 [原 PatchIR README](docs/PatchIR-0.2-README.md)、[架构](docs/architecture.md)、[匹配与审计](docs/alignment-quality.md) 和 [原 V3.2.3 README](scripts/patchdec_v323/README.md)。原项目 v0.2 的历史脚本（如 `generate_asm_diffs.py`、`build_decompile_dataset.py`）仅为复现之前旧数据格式，不参与新流程。

## 13. 验收建议

1. LLVM18 构建和原有 C++/Python 回归测试通过；新 typed-pointer IR 集成测试通过。
2. Batch1 pilot 覆盖 cjson/libgit2/lz4 与 O0~O3，检查 IR 读取失败原因、共同样本数量、`audit.issues=[]`。
3. 对相同 sample_id 比较 IR 行数、token 数、未匹配 SSA/块统计；检查小补丁是否仍有大量编号变化，检查常量/控制流真实变化是否保留。
4. 扩展 Batch1 全量，随后四批全局统一索引；完成全部 split 审计。
5. 先 ASM→C 基线，再基于共同样本训练普通 IR 与 PatchIR 监督实验；相同训练步数/预算与同一测试样本评估。

本项目不是对所有 C/LLVM 程序语义等价的形式化验证，也未承诺在全部真实历史模块上成功或达到某个固定缩减率。完整插件编译与实际 12,060 条样本性能/质量验证由你已有 LLVM14/18 服务器完成。
