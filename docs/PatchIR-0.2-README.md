# PatchIR v0.2

将同一编译器、同一优化级别的 before/after LLVM IR 转换成稳定表示，减少命名和布局噪声，让补丁改动更集中。C++ 插件负责 LLVM 变换与分析，Python 负责版本对齐、Diff、审计及数据工具。

v0.2 保留 v0.1 的默认算法和非消融功能，拆分调度模块，移除六阶段消融配置和历史实验产物。架构、产物格式和语义边界见 [docs/architecture.md](docs/architecture.md)。

## 构建

需要 LLVM **18.x** 开发库与同版本 `opt`、CMake ≥3.20、C++17、Python ≥3.10、GNU-compatible `diff`。测试另需同版本 `clang`、`lli`。核心 Python 包只用标准库。

```sh
cmake -S . -B build -DLLVM_DIR="$(llvm-config --cmakedir)" -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
python3 -m patchir compare examples/before.ll examples/after.ll -o output
```

也可一键构建并比较：

```sh
./scripts/run.sh examples/before.ll examples/after.ll output
```

多 LLVM 环境可在子命令前指定工具和插件：

```sh
python3 -m patchir --opt opt-18 --plugin build/PatchIR.so compare before.ll after.ll -o output
```

`--timeout` 默认为每个 LLVM 子进程 120 秒。插件默认位置是项目的 `build/PatchIR.so`，可通过 `PATCHIR_PLUGIN` 覆盖。可选 `python3 -m pip install -e .` 安装 `patchir` 命令；wheel 不包含 C++ 插件。

## 常用命令

```sh
# 主要函数的完整 Diff，默认模型视图
python3 -m patchir function-diff before.ll after.ll -o patch.diff

# 显式选函数、保留原生指令表示，并输出独立审计目录
python3 -m patchir function-diff before.ll after.ll -o patch.diff \
  --function target --lossless --audit-dir audit

# 全模块比较，生成 PIR、Diff、映射和统计
python3 -m patchir compare before.ll after.ll -o output

# 单文件规范化；raw 跳过 SSA 提升与部分化简
python3 -m patchir normalize before.ll -o before.pir
python3 -m patchir normalize before.ll -o before.raw.pir --raw
python3 -m patchir verify before.pir

# manifest 批处理，单例失败仍继续其余样本
python3 -m patchir batch pairs.json -o batch-output
```

manifest 是数组；相对路径以 manifest 所在目录为准：

```json
[
  {"id": "fix", "before": "before.ll", "after": "after.ll", "label": "different"},
  {"id": "control", "before": "before.ll", "after": "before.ll", "label": "equivalent"}
]
```

标签可省略（unknown），不能从 Diff 自动推断。`id` 必须是唯一单层目录名。失败返回非零状态；batch 的 `summary.json` 包含逐例结果及失败记录。

`function-diff` 优先选择 `llvm.used` / `llvm.compiler.used` 唯一保留的已定义函数，否则选择唯一函数定义；有歧义时必须指定 `--function`。输出保留完整函数上下文，但省略 `---`、`+++`、`@@` 头部，因此不能直接交给 `patch`。相同函数体输出空文件。辅助函数或模块上下文的独立修改需查看 `compare`。

## 匹配质量与诊断视图

匹配现在区分元数据附件与指令主体，并识别利用 padding 插入/删除字段的结构体布局变化。实际字段偏移变化仍保留；跨块 load 使用地址、用途和内存上下文辅助匹配。参数用途的重复次数变化不再单独阻止对应，但有歧义的候选仍不强配。

`alignment.json` 的 `quality` 按函数记录未对齐、只重命名、重命名加布局及最终视图的增删行数，以及未匹配比例、块移动、匹配依据、地址变化和缺少内容的外部全局符号。默认仅在**同一名称映射**的两个合法布局间选择较短模型视图，不以最短文本判断对应关系或等价性。完整行为及字段说明见 [匹配与审计](docs/alignment-quality.md)。

Expat Top10 的 40 对输入总增删行数减少 27.8%；扩展评估的 1,877 对有效输入中，185 对改善、其余不变。评估范围、逐样本结果和复现命令见 [Expat 评估报告](docs/expat-evaluation.md)。

默认仍显示诊断调用的整数参数。需要压缩浏览或训练视图时，可显式选择：

```sh
# 只隐藏标准 __assert_fail 的常量行号参数
python3 -m patchir function-diff before.ll after.ll -o diagnostic.diff \
  --diagnostic-lines --audit-dir audit

# 另按明确的函数名、参数位置、类型和参数个数隐藏自定义诊断参数
python3 -m patchir function-diff before.ll after.ll -o diagnostic.diff \
  --diagnostic-lines --diagnostic-policy examples/expat-diagnostic-policy.json \
  --audit-dir audit
```

这些选项只影响非可执行模型视图，不能与 `--lossless` 同用。原始输入和完整 PIR 保留所有参数；`model-policy.json` 和 `run.json` 记录被隐藏的原值。外部字符串只有声明、没有 initializer 时会记录为 unresolved；不会猜测 `.str.N` 的内容，也不会据此宣称空 diff 等价。

## 数据工具

原有脚本入口与筛选规则保留；具体参数可运行 `--help`。部分数据脚本延用 `/home/jiang/dataset/…` 默认路径，其他机器应显式传入路径。以下示例中的路径均为占位符。

| 工具 | 用途 |
| --- | --- |
| `scripts/generate_dataset_diffs.py` | Clang O0–O3 批量函数 Diff，命名为 `patchir_oN_增删行数.diff`，支持增量及多进程 |
| `scripts/evaluate_dataset.py` | 单个样本目录的同构建配对评估、同输入及重复运行对照 |
| `scripts/evaluate.py` | 自建样本实验和受控执行验证 |
| `evaluate_patchir.py` | hash 样本目录批量评估，生成 CSV/JSON 汇总和失败诊断 |
| `select_top_patchir_diffs.py` | 根据评估明细挑选差异最大的样本，生成列表、重跑脚本或执行 Diff |
| `scripts/generate_source_diffs.py` | 从 SQLite 源码生成原始、格式和变量归一化 Diff |
| `scripts/generate_asm_diffs.py` | 从对象文件提取目标函数汇编并生成 Diff |
| `scripts/build_decompile_dataset.py` | Clang O1 汇编到源码补丁 JSONL，按项目和精确重复隔离训练/验证集 |

```sh
python3 scripts/generate_dataset_diffs.py --root /path/to/c --workers 4 --incremental
python3 scripts/evaluate_dataset.py /path/to/c/2 -o /path/to/evaluation
python3 evaluate_patchir.py --samples-dir /path/to/samples --output-dir /path/to/evaluation
python3 select_top_patchir_diffs.py --details /path/to/evaluation/details.csv \
  --samples-dir /path/to/samples --output-dir /path/to/top --top 10
python3 scripts/generate_source_diffs.py --root /path/to/c --db /path/to/vulnerability.db
python3 scripts/generate_asm_diffs.py --root /path/to/c --db /path/to/vulnerability.db
python3 scripts/build_decompile_dataset.py --root /path/to/c --db /path/to/vulnerability.db \
  --output /path/to/data.jsonl
```

源码处理还需 `clang-format`，语法后端依赖见 `scripts/requirements-source.txt`；汇编工具需要 GNU-compatible `objdump`。数据构建器自身仅需 Python 标准库，SQLite 只读。

数据构建器以 `source_norm.diff` 为目标，不使用 `source_val_norm.diff`；存在 O1 零变化标记的 ID 跳过。主 JSONL 是训练与验证的全集，训练应使用 `.train.jsonl`，评估使用 `.validation.jsonl`。划分确定性且按项目及精确重复隔离，验证集有意偏向较短函数；不声称能排除所有代码克隆。

## 测试与兼容检查

```sh
ctest --test-dir build --output-on-failure
# 或直接执行同一套测试
python3 -m unittest discover -s tests -v

# 两个版本都需已构建；报告必须在两个项目目录之外
python3 scripts/check_compatibility.py \
  --reference /path/to/v0.1 --candidate /path/to/v0.2 \
  --output /tmp/patchir-compatibility.json
```

检查器对样例与实际存在的回归配对比较默认/raw PIR、模块 Diff、默认/完整函数 Diff、名称映射、语义分析、稳定统计和同输入对照。仅排除阶段实验字段和运行时间；不以测试通过宣称一般程序等价性。

## 相对 v0.1 的接口变化

- 移除 `--disable-pass`、`--experiment-report`、`scripts/ablate.py`、`PipelineConfig`、阶段组合及独立阶段 opt pass。`PATCHIR_DISABLE` 不再控制流水线。
- `experiment.json` 改为简洁的 `run.json`，保留输入/插件 SHA256、LLVM 版本和模式信息；不记录阶段配置或阶段计时。
- 分析 JSON 不再含 `native_stages`；`model-policy.json` 保留实际过滤策略与语义提醒，移除消融配置。
- `patchir.driver` 保留正常 Python API 导出；带消融配置的旧调用需调整。
- 从其他目录启动一键脚本和筛选脚本时，默认选择脚本所属项目；`evaluate_patchir.py` 默认使用当前工作目录，可用 `--project-root` 显式指定。输入/输出的相对路径仍以调用者目录为准。
- 产品版本为 0.2.0；PIR 文本头 `PatchIR 1 / LLVM 18` 是原有方言标识，为兼容保持不变。

输出请使用独立目录。重用 v0.1 的输出目录时，历史 `experiment.json` 不会自动删除，不能据此判断本次运行结果；应看返回码和 `run.json`。
