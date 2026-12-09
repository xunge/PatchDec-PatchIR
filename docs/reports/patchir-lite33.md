# PatchIR-Lite：33条真实数据回归

输入：`/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429`。输出：`output/lite33-final-data`；额外测试：`output/lite-setnumber-final-data`。只读复用已有 Clang18 数据，无历史源码重新编译，无 CFG/SSA 重新匹配。

33条编译变体、10个独立源码补丁、9个目标函数；O0=10、O1=9、O2=7、O3=7。Full/Lite 每条相同 sample_id、split、16字段；其余13字段逐字一致。C Diff 均为137条修改行，PIR Diff 均为645条修改行。投影失败0、空 Lite 修改0、五类任务标签冲突0。389个属性实例被省略，指令、常量、块/SSA及重复边保持。此批数据不是33个独立补丁。

真实 tokenizer：Qwen2.5-Coder-14B 本地 tokenizer.json，add_special_tokens=False；路径及 SHA256 在 JSON 报告中。这里仅测量模型文本，不包含聊天模板和任务提示词。

| 文本 | Full tokens 总计 | Lite tokens 总计 | 加权缩减率 |
|---|---:|---:|---:|
| Before | 48248 | 47682 | 1.173% |
| After | 49753 | 49185 | 1.142% |
| Diff | 56728 | 56154 | 1.012% |

缩减约1%，没有修改行数缩减。当前 Full 已省略部分属性，不能据此声称大幅降低训练难度或语义等价，也未启动模型训练。

五类任务经实际输入/标签去重后的 Full/Lite 数量均为28、27、28、28、28（依次 ASM→PIR、PIR→C、ASM→C、ASM+PIR→C、ASM→PIR+C）；共同全任务集合27条。LLVM 辅助标签从原 global.sqlite 读取并验证证据，导出28条。任务冲突和空 Diff 的合成测试独立验证整组隔离及直接基线保留。

Lite 检查：白名单位置删除、逐块结构 token/指令/SSA/CFG/PHI/访存/调用/常量证书、幂等性、最短编辑距离、Diff 双向重建全部通过。原始 Full 对应33份 ELF/IR/context 重新审计通过；这是 Full 原产物验证，不是 Lite LLVM 等价验证。SetNumberHelper 额外4条覆盖 O0～O3，投影失败0、Full/Lite Diff 分别26/20修改行，4份原始产物审计通过，包含既有浮点/NaN 常量数据。parse_object O1 保持53行，decode_array_index_from_pointer O3 保持21行，未改写匹配结果。

- [完整统计与分位数、按优化等级/项目分组](patchir-lite33-summary.json)
- [逐样本CSV：Before/After/Diff行数、字符数、token数和检查结果](patchir-lite33-samples.csv)
- [Lite源数据对照审计](patchir-lite33-audit.json)
- [33条Full原始产物审计](patchir-lite33-full-native-audit.json)
- [SetNumberHelper统计](patchir-lite-setnumber-summary.json)
- [SetNumberHelper原产物审计](patchir-lite-setnumber-native-audit.json)

## 逐样本摘要

所有列为实际 tokenizer 结果；修改行数按删除+新增计。完整sample_id及其余指标见CSV。

| sample_id前12位 | 函数 | 优化 | Full/Lite修改行 | Full/Lite Diff tokens | 重建/结构 |
|---|---|---|---:|---:|---|
| 08980ad26ad5 | cJSON_DetachItemViaPointer | O0 | 10/10 | 857/857 | 通过 |
| 0940d999375e | decode_array_index_from_pointer | O2 | 12/12 | 901/891 | 通过 |
| 0ac5203d67ba | cJSON_DetachItemViaPointer | O3 | 37/37 | 970/957 | 通过 |
| 1b43fa5cbe73 | parse_object | O1 | 53/53 | 6030/6002 | 通过 |
| 311feb7abeeb | parse_object | O2 | 14/14 | 4906/4880 | 通过 |
| 325fca9f1b5e | cJSON_Duplicate_rec | O2 | 11/11 | 2229/2185 | 通过 |
| 4e77e4b01799 | cJSON_SetValuestring | O3 | 9/9 | 932/889 | 通过 |
| 5688e6263c00 | cJSON_Duplicate_rec | O3 | 11/11 | 2229/2185 | 通过 |
| 589ca00da106 | print | O0 | 2/2 | 1548/1547 | 通过 |
| 5a992fbc10cf | cJSON_SetValuestring | O2 | 9/9 | 932/889 | 通过 |
| 5d41b266bcb4 | cJSON_DetachItemViaPointer | O3 | 41/41 | 979/966 | 通过 |
| 60e0fc90c619 | cJSON_Duplicate_rec | O1 | 13/13 | 2410/2366 | 通过 |
| 64c7cc07f9e1 | cJSON_DetachItemViaPointer | O0 | 10/10 | 928/928 | 通过 |
| 65081396c5a0 | decode_array_index_from_pointer | O3 | 21/21 | 1055/1045 | 通过 |
| 6b3a7f77c6b0 | cJSON_Delete | O3 | 8/8 | 1038/1026 | 通过 |
| 7570edb9bfa3 | cJSON_Delete | O2 | 8/8 | 1038/1026 | 通过 |
| 78f50af5b9b7 | cJSON_DetachItemViaPointer | O1 | 30/30 | 964/951 | 通过 |
| 803fbf42bfd6 | parse_object | O3 | 14/14 | 4906/4880 | 通过 |
| 840fe6e3e914 | cJSON_Duplicate_rec | O0 | 21/21 | 2181/2181 | 通过 |
| 8c18170de170 | print | O1 | 6/6 | 1641/1593 | 通过 |
| a9c7ddc85244 | decode_array_index_from_pointer | O0 | 3/3 | 1125/1124 | 通过 |
| aee4e853d0a1 | cJSON_PrintBuffered | O0 | 1/1 | 701/701 | 通过 |
| b086dbdac5ed | cJSON_Delete | O1 | 8/8 | 944/932 | 通过 |
| b6f7b1c2ddde | cJSON_DetachItemViaPointer | O1 | 26/26 | 876/863 | 通过 |
| c74d5701304f | cJSON_SetValuestring | O1 | 9/9 | 1031/988 | 通过 |
| cd14344ecb08 | cJSON_PrintBuffered | O1 | 1/1 | 792/755 | 通过 |
| cd2244aad2d7 | parse_object | O0 | 21/21 | 4122/4121 | 通过 |
| d2518b2baf4b | decode_array_index_from_pointer | O1 | 20/20 | 984/974 | 通过 |
| d408208292d0 | cJSON_DetachItemViaPointer | O2 | 41/41 | 979/966 | 通过 |
| d440eb524734 | cJSON_SetValuestring | O0 | 14/14 | 1049/1049 | 通过 |
| df4574c1db11 | cJSON_DetachItemViaPointer | O2 | 37/37 | 970/957 | 通过 |
| e0532d46b4b1 | parse_number | O0 | 120/120 | 3521/3520 | 通过 |
| e9fe163bcbc0 | cJSON_Delete | O0 | 4/4 | 960/960 | 通过 |

测试命令、已知解析支持边界与可复现命令见 [使用指南](../patchir-lite.md)。

## 测试结果

`PATH=/usr/lib/llvm-18/bin:$PATH .venv/bin/python -m pytest -q -rs tests integration_tests`：**299 passed，2 skipped，77 subtests passed**。两项跳过分别是需要显式设置 PATCHDEC_TEST_PYTHON/PATCHDEC_TEST_FORMAT 的临时仓库端到端测试，以及需要 PATCHDEC_UPGRADE_REAL_ROOT 的旧捕获产物升级测试；未把它们计为通过。单独执行本次33+4条已有产物回归和原始产物审计均通过。
