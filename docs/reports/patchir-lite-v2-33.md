# PatchIR-Lite V2：33条真实样本回归

Full 和 Lite V1 的实现/数据冻结 SHA256 均通过，从原 Full 重导出的 V1 train.jsonl 与原 V1 字节完全一致。Full 输入为 `/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429`；V1 为 `output/lite33-final-data`；V2 全规则输出为 `output/lite-v2-33-final-data`。不重新编译历史 C 项目，不重新匹配 CFG/SSA，不修改源码/汇编归一化。

共33条编译变体、10个独立源码补丁、9个目标函数（O0=10、O1=9、O2=7、O3=7）；不是33个独立补丁。三方 ID、patch_id、优化等级、split 及13个非 PatchIR 字段逐字一致。V2失败0、缺失ID0、新增标签冲突0、空补丁0。C Diff 始终137修改行；三方 IR Diff 均645修改行。

使用本机 Qwen2.5-Coder-14B/tokenizer.json，add_special_tokens=False；完整路径和SHA256见JSON。长度不含提示词/聊天模板，不能推断训练收益或原生 LLVM 语义等价。

| 指标 | Full | Lite V1 | V2全规则 |
|---|---:|---:|---:|
| Before tokens | 48248 | 47682 | 47502 |
| After tokens | 49753 | 49185 | 49111 |
| Diff tokens | 56728 | 56154 | 56098 |
| Diff字符数 | 100640 | 98370 | 98813 |
| Diff修改行数 | 645 | 645 | 645 |

V2全规则 Diff token 相对 Full 减少 1.111%，相对 V1 仅再减少 0.100%；字符数则比V1增加443。地址显式化单独开启增加约0.83% Diff token，不是压缩规则。关闭地址规则、开启其余四项的实验输出为 `output/lite-v2-33-without-address-data`，Diff token 为 55626，字符数为 97202，修改行数仍645。规则独立选择，不将全规则配置作为压缩最优方案。

## 独立规则消融

下表均从原 Full 单独开启该条规则，不把各行缩减量直接相加。

| 规则 | Diff tokens | 相对Full token缩减 |
|---|---:|---:|
| strip-inferred-attributes | 56154 | 1.012% |
| strip-lifetime-intrinsics | 56624 | 0.183% |
| abstract-arithmetic-flags | 56648 | 0.141% |
| normalize-memory-intrinsics | 56376 | 0.621% |
| normalize-address-expressions | 57200 | -0.832% |

全规则实际改动：V1属性389个实例涉及213行；生命周期8条；运算标志43行；内存intrinsic63行；地址表达式144行。3处无法证明 inbounds 中间约束安全的数组 GEP 保留原文，另有未支持调用形式保持原文。未知intrinsic及命名类型无法证明映射时都采用保留策略。

## 结构和数据质量

以下计数汇总33条的Before+After；内存intrinsic在结构检查中按同一操作适配，不把DSL拼写变化当作指令删除。

| 结构 | Full | V1 | V2全规则 |
|---|---:|---:|---:|
| 指令 | 4326 | 4326 | 4318 |
| 基本块 | 1147 | 1147 | 1147 |
| SSA定义（不含参数） | 2605 | 2605 | 2605 |
| SSA引用出现次数 | 7350 | 7350 | 7342 |
| PHI | 231 | 231 | 231 |
| load | 738 | 738 | 738 |
| store | 428 | 428 | 428 |

减少的8条仅为无结果生命周期辅助调用，其8个指针引用相应省略；可见计算的SSA定义、逐指令引用关系、基本块身份、CFG及PHI多重前驱保持。未删除分配/释放、load/store、memcpy/memset/memmove。全部Diff双向重建、最小插入删除距离、规则重放、幂等性和数据流检查通过。GEP通过真实LLVM18 DataLayout计算；抵消溢出、字段偏移超过索引宽度的专项用例保留原GEP。

五任务按实际输入/标签去重后为 ASM→C 28、ASM→IR 28、IR→C 27、ASM+IR→C 28、ASM→IR+C 28。三方及各条规则均没有新增输入标签冲突或空补丁。仅V2不合格不会删除直接ASM→C基线。

Full的33份原始Clang18 ELF/IR/context审计通过；这是原产物验证，不是V2 LLVM可执行性或语义等价证明。额外 SetNumberHelper O0～O3 四条三方回归全部通过，Full/V1/V2修改行分别26/20/20，浮点/NaN常量与汇编保持，详见附表JSON。

print O1 两侧 `pir_only0` 可关联到 `.data` 的24字节 global_hooks：真实LLVM布局和ELF初始化重定位在0/8/16偏移分别为malloc/free/realloc，每侧7个机器码引用。此证据只在报告中，不注入ASM，不替换IR alias，不证明可变全局运行时的内容。

## 可审查文件

- [逐样本CSV：Before/After/Diff行数、字符数、token及质量结果](patchir-lite-v2-33-samples.csv)
- [完整统计：分位数、按优化等级、独立规则、空补丁、冲突及结构](patchir-lite-v2-33-summary.json)
- [V2规则与参数manifest](patchir-lite-v2-33-manifest.json)
- [V2重放审计](patchir-lite-v2-33-audit.json)
- [Full/V1冻结检查](patchir-lite-v2-freeze-check.json)
- [原Full产物审计](patchir-lite-v2-full33-native-audit.json)
- [全局引用证据](patchir-lite-v2-global-evidence.json)
- [SetNumberHelper额外四条统计](patchir-lite-v2-setnumber-summary.json)
- [关闭地址规则的配置统计](patchir-lite-v2-without-address-summary.json)

## 逐样本 Diff 摘要

每格按Full/V1/V2顺序，完整sample_id见CSV。每条重建、最短编辑距离和结构检查通过。

| sample_id前12位 | 函数 | 优化 | 修改行数Full/V1/V2 | Diff tokens Full/V1/V2 |
|---|---|---|---:|---:|
| 08980ad26ad5 | cJSON_DetachItemViaPointer | O0 | 10/10/10 | 857/857/857 |
| 0940d999375e | decode_array_index_from_pointer | O2 | 12/12/12 | 901/891/896 |
| 0ac5203d67ba | cJSON_DetachItemViaPointer | O3 | 37/37/37 | 970/957/947 |
| 1b43fa5cbe73 | parse_object | O1 | 53/53/53 | 6030/6002/6088 |
| 311feb7abeeb | parse_object | O2 | 14/14/14 | 4906/4880/4959 |
| 325fca9f1b5e | cJSON_Duplicate_rec | O2 | 11/11/11 | 2229/2185/2143 |
| 4e77e4b01799 | cJSON_SetValuestring | O3 | 9/9/9 | 932/889/889 |
| 5688e6263c00 | cJSON_Duplicate_rec | O3 | 11/11/11 | 2229/2185/2143 |
| 589ca00da106 | print | O0 | 2/2/2 | 1548/1547/1524 |
| 5a992fbc10cf | cJSON_SetValuestring | O2 | 9/9/9 | 932/889/889 |
| 5d41b266bcb4 | cJSON_DetachItemViaPointer | O3 | 41/41/41 | 979/966/956 |
| 60e0fc90c619 | cJSON_Duplicate_rec | O1 | 13/13/13 | 2410/2366/2324 |
| 64c7cc07f9e1 | cJSON_DetachItemViaPointer | O0 | 10/10/10 | 928/928/928 |
| 65081396c5a0 | decode_array_index_from_pointer | O3 | 21/21/21 | 1055/1045/1050 |
| 6b3a7f77c6b0 | cJSON_Delete | O3 | 8/8/8 | 1038/1026/996 |
| 7570edb9bfa3 | cJSON_Delete | O2 | 8/8/8 | 1038/1026/996 |
| 78f50af5b9b7 | cJSON_DetachItemViaPointer | O1 | 30/30/30 | 964/951/941 |
| 803fbf42bfd6 | parse_object | O3 | 14/14/14 | 4906/4880/4959 |
| 840fe6e3e914 | cJSON_Duplicate_rec | O0 | 21/21/21 | 2181/2181/2181 |
| 8c18170de170 | print | O1 | 6/6/6 | 1641/1593/1504 |
| a9c7ddc85244 | decode_array_index_from_pointer | O0 | 3/3/3 | 1125/1124/1177 |
| aee4e853d0a1 | cJSON_PrintBuffered | O0 | 1/1/1 | 701/701/669 |
| b086dbdac5ed | cJSON_Delete | O1 | 8/8/8 | 944/932/902 |
| b6f7b1c2ddde | cJSON_DetachItemViaPointer | O1 | 26/26/26 | 876/863/853 |
| c74d5701304f | cJSON_SetValuestring | O1 | 9/9/9 | 1031/988/988 |
| cd14344ecb08 | cJSON_PrintBuffered | O1 | 1/1/1 | 792/755/673 |
| cd2244aad2d7 | parse_object | O0 | 21/21/21 | 4122/4121/4176 |
| d2518b2baf4b | decode_array_index_from_pointer | O1 | 20/20/20 | 984/974/979 |
| d408208292d0 | cJSON_DetachItemViaPointer | O2 | 41/41/41 | 979/966/956 |
| d440eb524734 | cJSON_SetValuestring | O0 | 14/14/14 | 1049/1049/1071 |
| df4574c1db11 | cJSON_DetachItemViaPointer | O2 | 37/37/37 | 970/957/947 |
| e0532d46b4b1 | parse_number | O0 | 120/120/120 | 3521/3520/3607 |
| e9fe163bcbc0 | cJSON_Delete | O0 | 4/4/4 | 960/960/930 |

完整套件命令 `PATH=/usr/lib/llvm-18/bin:$PATH .venv/bin/python -m pytest -q -rs tests integration_tests`：333 passed、2 skipped、77 subtests passed。两项跳过为需显式设置 PATCHDEC_TEST_PYTHON/PATCHDEC_TEST_FORMAT 的原端到端fixture和需 PATCHDEC_UPGRADE_REAL_ROOT 的旧升级fixture，未计为通过。memcpy/memmove/atomic-intrinsic、ABI生命周期回退、词法失败及真实33条专项均已包含并通过。独立复审问题均已修复；当前真实33+4回归无失败。命令见[使用指南](../patchir-lite-v2.md)。
