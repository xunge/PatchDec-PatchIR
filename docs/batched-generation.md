# 本地 Git 历史批量生成（Clang 18）

入口 `scripts/generate_all45.sh` 自动读取相邻 `git-histories/` 的项目目录，按名称排序，
每五个项目组成一批，最多同时启动九个批次协调进程。当前本地目录为 45 个项目。
批次内部 build/normalize/PatchIR 并发默认均为 1，优化级别为 O0/O1/O2/O3。
各批次拥有独立 workspace、SQLite、上下文存储与日志；使用本地历史，无须 clone。

## 执行

当前机器已具备主要 LLVM18 工具，但未安装 `clang-format-18`。先安装：

```bash
sudo apt install -y clang-format-18
cd /home/jiang/projects/patchdec/PatchDec-PatchIR-1.0

# 可选：仅检查工具、仓库、固定提交和分组，不创建生成目录
bash scripts/generate_all45.sh --dry-run

# 正式开始：45 项目 / 每批 5 项目 / 9 批并行，带进度条
bash scripts/generate_all45.sh

# 中断后，以相同内容配置恢复；并发数可以降低
bash scripts/generate_all45.sh --resume
# bash scripts/generate_all45.sh --resume --batch-processes 3
```

脚本使用上游 `patchdec-dataset/.venv/bin/python`，该环境当前已有 PyYAML/tree-sitter/tree-sitter-c。
如换环境，执行：

```bash
/path/to/python -m pip install 'PyYAML>=6' 'tree-sitter>=0.23,<0.26' 'tree-sitter-c>=0.23,<0.25'
PYTHON=/path/to/python bash scripts/generate_all45.sh
```

CLI 所有参数见 `python3 scripts/generate_dataset.py --help`。可以用 `--projects cjson,lz4`
选择子集、`--batch-size` 改分组大小、`--batch-processes` 改同时运行的批数。
工作目录和最终目录可用 `WORK_ROOT` / `DATASET_OUT` 环境变量覆盖。
脚本传递的默认参数可以在命令末尾覆盖；内容配置变更必须使用新工作目录。

## 路径和内容

默认最终目录：`/home/jiang/projects/patchdec/dataset_clang18/`。只包含：

```text
train.jsonl
validation.jsonl
test.jsonl
manifest.json
```

每行 JSON 是一个历史函数补丁的一个优化变体，字段如下：

| 字段 | 含义 |
|---|---|
| sample_id, project, patch_id, optimization | 四个样本标识，不加入模型输入 |
| source_before, source_after | 原始 C 函数 |
| source_normalized_before, source_normalized_after | 现有 V3.2.3 canonical 归一化函数 |
| source_normalized_diff | 归一化 C 函数完整上下文补丁 |
| assembly_raw_before, assembly_raw_after | 原始函数反汇编，含相对地址、原符号和重定位 |
| assembly_normalized_before, assembly_normalized_after | function-only 函数符号归一化汇编 |
| patchir_before, patchir_after | 修改前、修改后的 PatchIR 函数模型视图 |
| patchir_diff | 两份 PatchIR 的完整上下文补丁 |

canonical 归一化沿用既有变量/类型/常量/符号策略，不是只改变量名。
PatchIR 默认 model 视图有损，不可当作 LLVM 可执行模块。Diff 保留行首空格和换行。
只有通过严格 common 质量规则的记录进入最终集合，空 PatchIR 补丁和冲突标签会隔离。
各批次原 normalized 输入统一建立全局索引，复用批内 PatchIR 结果，检查跨批 source/ASM
泄漏以及全部既有任务的输入标签冲突。最终集合不重复导出多套 SFT，训练时自行读取所需字段。

工作数据：`/home/jiang/projects/patchdec/runs/clang18_all45/`，含逐批日志、
`failures.jsonl`、归一化质量报告、`patchir.sqlite.report.json`、全局 SQLite、进度事件及运行身份。
完整历史 `.ll`、`.o` 和捕获上下文仍用于校验，不进入最终训练目录。
失败的阶段在终端给出日志路径；有批次失败时不发布最终数据。

进度分别显示提交扫描、编译提交工作区、优化变体组装、归一化、PatchIR 和全局检查/导出；
不将不同耗时阶段累加为虚假的总体百分比。非交互终端定期输出快照，完整日志按阶段落盘。
Ctrl-C 会停止本次运行的进程树（包括独立 session 的编译器）；被强制停止的临时 worktree
可能保留在工作目录中，恢复时可复用已提交缓存。

恢复会校验原配置、仓库 refs、代码和工具版本/哈希以及已完成阶段的输出哈希。
Clang14 旧缓存不复用。输入仓库更新、配置或代码变更后，应使用新的 WORK_ROOT 和 DATASET_OUT。
已完成输出损坏时拒绝继续，避免默默覆盖。沿用原配置中的历史时间窗口与项目 split；
默认 projects.yaml 的时间窗口是 2015-01-01 至 2025-12-31，不会自动扩大为全部历史。

## 实现范围

本项目新增 generation/progress/merge/minimal 模块与两个启动脚本；原有 pipeline 的索引、
PatchIR 和 cohort 过滤加入可选进度。随包上下文捕获工具增加兼容 CDB 的 clang-18 / clang++-18
入口，归一化支持已完成缓存的恢复。相邻上游 patchdec-dataset 的 util/mine/build/cli 也已修改：
可选进度、批次严格错误传播，以及仅替换编译器文件名的 CXX 路径生成。
