# 简洁地址：33条四版本回归

本次只新增独立地址展示模式，复用实际 Clang/LLVM18 模块、编译缓存及 Full 中已匹配的身份。未编译历史 C 项目、未运行核心 CFG/SSA 匹配。Full、Lite V1、Lite V2 文件与冻结算法哈希保持不变，见 [冻结检查](compact-address-freeze-check.json)。

## 总体结果

|版本|Before tokens|After tokens|Diff字符|Diff tokens|Diff修改行|IR Pair输入tokens|
|---|---:|---:|---:|---:|---:|---:|
|full|48248|49753|100640|56728|645|98001|
|v1|47682|49185|98370|56154|645|96867|
|v2|47502|49111|98813|56098|645|96613|
|compact|46305|47771|94961|54621|645|94076|

真实 tokenizer 为本地 Qwen2.5-Coder-14B tokenizer，报告记录文件哈希。精确字段独立编码、不加特殊 token；Pair以两个换行连接，不含 chat 模板开销。ASM→IR 的输入 ASM Pair 和 IR→C 的输出 C Diff 完全不变。简洁版相对 V2 的 IR Pair 输入减少 **2.626%**，PatchIR Diff 输出减少 **2.633%**；相对 Full 分别减少 **4.005%** 和 **3.714%**。不据此推断模型精度或训练收益。

简洁版 Diff 字符 **94961**，与参考95063不同：除了缩短已有144处地址表达式，还安全转换了先前保留的3条数组 GEP。未使用参考数字调参。累计147处转换，其中107处动态、40处常量；全部147处符合当前样本已证明的默认短语法。

## 结构与质量

- 33条 sample_id、patch_id、源码、汇编、优化等级及划分一致，均为16字段。
- 四个版本的 Diff 双向重建、最小行级编辑距离、SSA定义/引用、CFG及PHI多重前驱检查通过。
- 简洁版还执行原模块哈希绑定、原生 DataLayout 查询、逐指令 SSA 使用序列及投影回放/幂等验证。比较时重新执行审计，拒绝导出后篡改和过期审计结果。
- V2与简洁版 Before+After 合计均为4318条指令、2605个SSA定义、7342次SSA引用、1147块、1734条CFG边和231个PHI。仅3条原始GEP改变操作名称；未增加或删除实际指令。
- loads738、stores428、freeze1均保持；V2中的8条生命周期省略及其余非地址规则保持冻结。
- 各任务新增输入标签冲突0，空补丁0，投影失败0。未向ASM注入IR或源码信息。
- 原生LLVM模块保持原样，沿用缓存中 engine_llvm_major=18、original_modules_verified、native_full_modules_verified 的结果；原有33条原生复核见 [Full审计](patchir-lite-v2-full33-native-audit.json)。模型视图不是可执行LLVM IR，也不宣称整个抽象视图语义等价。

3条 parse_number O0 数组 GEP 的零首索引、i8元素大小、i64动态索引由LLVM类型迭代器和DataLayout确认，只有一个非零贡献，不引入中间溢出约束丢失。多非零 inbounds 路径、超宽索引、不可表示的步长/偏移、未知命名类型等继续保守回退。当前33条没有剩余GEP回退；两条既有调用形状诊断在生命周期和内存规则中分别保留。

## 按优化等级

|优化|版本|Before tokens|After tokens|Diff字符|Diff tokens|修改行|
|---|---|---:|---:|---:|---:|---:|
|O0|full|13873|15220|30534|16992|206|
|O0|v1|13869|15216|30498|16988|206|
|O0|v2|13925|15315|30960|17120|206|
|O0|compact|13548|14895|29618|16583|206|
|O1|full|13673|13323|27790|15672|166|
|O1|v1|13429|13077|26840|15424|166|
|O1|v2|13241|12904|26627|15252|166|
|O1|compact|12901|12544|25597|14872|166|
|O2|full|10343|10605|21048|11955|132|
|O2|v1|10184|10446|20406|11794|132|
|O2|v2|10160|10446|20503|11786|132|
|O2|compact|9920|10166|19763|11506|132|
|O3|full|10359|10605|21268|12109|141|
|O3|v1|10200|10446|20626|11948|141|
|O3|v2|10176|10446|20723|11940|141|
|O3|compact|9936|10166|19983|11660|141|

## 逐样本 Diff

表内各版本的重建、最小编辑距离和图结构检查均通过。完整Before/After/字符/token数据见 [CSV](compact-address-33-samples.csv)。

|函数|优化|Full修改行|V1修改行|V2修改行|简洁修改行|V2字符→简洁字符|V2 tokens→简洁tokens|
|---|---|---:|---:|---:|---:|---:|---:|
|cJSON_DetachItemViaPointer|O0|10|10|10|10|1682 → 1682|857 → 857|
|decode_array_index_from_pointer|O2|12|12|12|12|1452 → 1402|896 → 876|
|cJSON_DetachItemViaPointer|O3|37|37|37|37|1743 → 1743|947 → 947|
|parse_object|O1|53|53|53|53|10011 → 9511|6088 → 5888|
|parse_object|O2|14|14|14|14|8198 → 7748|4959 → 4779|
|cJSON_Duplicate_rec|O2|11|11|11|11|3779 → 3779|2143 → 2143|
|cJSON_SetValuestring|O3|9|9|9|9|1690 → 1555|889 → 839|
|cJSON_Duplicate_rec|O3|11|11|11|11|3779 → 3779|2143 → 2143|
|print|O0|2|2|2|2|2782 → 2732|1524 → 1504|
|cJSON_SetValuestring|O2|9|9|9|9|1690 → 1555|889 → 839|
|cJSON_DetachItemViaPointer|O3|41|41|41|41|1780 → 1780|956 → 956|
|cJSON_Duplicate_rec|O1|13|13|13|13|4066 → 4066|2324 → 2324|
|cJSON_DetachItemViaPointer|O0|10|10|10|10|1792 → 1792|928 → 928|
|decode_array_index_from_pointer|O3|21|21|21|21|1672 → 1622|1050 → 1030|
|cJSON_Delete|O3|8|8|8|8|1861 → 1756|996 → 966|
|cJSON_Delete|O2|8|8|8|8|1861 → 1756|996 → 966|
|cJSON_DetachItemViaPointer|O1|30|30|30|30|1736 → 1736|941 → 941|
|parse_object|O3|14|14|14|14|8198 → 7748|4959 → 4779|
|cJSON_Duplicate_rec|O0|21|21|21|21|3894 → 3894|2181 → 2181|
|print|O1|6|6|6|6|2808 → 2603|1504 → 1434|
|decode_array_index_from_pointer|O0|3|3|3|3|2032 → 1782|1177 → 1077|
|cJSON_PrintBuffered|O0|1|1|1|1|1258 → 1223|669 → 659|
|cJSON_Delete|O1|8|8|8|8|1723 → 1618|902 → 872|
|cJSON_DetachItemViaPointer|O1|26|26|26|26|1581 → 1581|853 → 853|
|cJSON_SetValuestring|O1|9|9|9|9|1858 → 1723|988 → 938|
|cJSON_PrintBuffered|O1|1|1|1|1|1261 → 1226|673 → 663|
|parse_object|O0|21|21|21|21|7262 → 7012|4176 → 4076|
|decode_array_index_from_pointer|O1|20|20|20|20|1583 → 1533|979 → 959|
|cJSON_DetachItemViaPointer|O2|41|41|41|41|1780 → 1780|956 → 956|
|cJSON_SetValuestring|O0|14|14|14|14|2050 → 1950|1071 → 1031|
|cJSON_DetachItemViaPointer|O2|37|37|37|37|1743 → 1743|947 → 947|
|parse_number|O0|120|120|120|120|6403 → 5851|3607 → 3370|
|cJSON_Delete|O0|4|4|4|4|1805 → 1700|930 → 900|

## 测试与复现

完整测试命令 `.venv/bin/python -m pytest -q -rs tests integration_tests`：**347 passed、2 skipped、77 subtests passed**。完整套件启动后新增的过期审计篡改回归单独运行：**1 passed**。两项跳过分别需要显式配置原生 fixture 环境变量和旧升级捕获数据根目录；未将其计为通过。

专项测试覆盖数组/嵌套数组、结构体对齐、动态/多级索引、非默认地址空间、32位默认地址、索引符号扩展/截断、独立GEP不合并、中间溢出、负偏移、缺少上下文回退、断点恢复和数据篡改。代码审查发现的“比较脚本信任过期审计”已通过先失败后成功的回归测试修复。

[执行命令与完整协议](../compact-address.md) · [机器统计](compact-address-33-summary.json) · [投影审计](compact-address-33-audit.json) · [manifest](compact-address-33-manifest.json)
