# 第六阶段新项目证据

六个函数均按历史修复和第一父提交配对。每个仓库一条，数据和许可见 data。本轮以真实边界错误为目标，属于便利抽样。先行采集因中断只保留了三题，其余来自补充检索。检索中遇到 GitHub 提交搜索频率限制，未完成计划中每类约三题的采集目标。所有已通过预检的题目均保留。

开发集来自[第四阶段](../stage4/sources.md)、[第五阶段主样本](../stage5/sources.md)和[第五阶段定向样本](../stage5/probe/probe5-selection.txt)。本次开发集历史成绩已知，不能当作新项目测试。

## lib6-1　scrapy/w3lib　is_url

[父版本源码](https://github.com/scrapy/w3lib/blob/b9d6f65c83f49358269d089a700c4e24cf578a36/w3lib/url.py) · [修复提交](https://github.com/scrapy/w3lib/commit/26263b068816dccb62ba215761f75ca7dc60e153) · [修复后源码](https://github.com/scrapy/w3lib/blob/26263b068816dccb62ba215761f75ca7dc60e153/w3lib/url.py) · [随附许可](data/six_lib-w3lib.txt)

Direct checks adapted from tests/test_url.py, including new test_is_url_scheme_case_insensitive and test_is_url_requires_delimiter. Additional controls for invalid schemes and empty input. Extracted complete top-level function without changes to code.

## lib6-2　Suor/funcy　cut_suffix

[父版本源码](https://github.com/Suor/funcy/blob/d2b98600021ef2d6760ca7db84b266decb4f2e3b/funcy/strings.py) · [修复提交](https://github.com/Suor/funcy/commit/e61bbc38c3fce0187546ea7b0e8199ee0213a3c0) · [修复后源码](https://github.com/Suor/funcy/blob/e61bbc38c3fce0187546ea7b0e8199ee0213a3c0/funcy/strings.py) · [随附许可](data/six_added-lib6-2.txt)

Study-designed direct assertions based on the reported empty suffix case in funcy #168, including ordinary suffix matches and non-matches. Extracted verbatim including docstring.

## list6-1　more-itertools/more-itertools　split_before

[父版本源码](https://github.com/more-itertools/more-itertools/blob/d92f081a089714e0aa92434c797fdd1a06da1290/more_itertools/more.py) · [修复提交](https://github.com/more-itertools/more-itertools/commit/ce676d24136e6efa932df8a4f3bf4801b89e1dd0) · [修复后源码](https://github.com/more-itertools/more-itertools/blob/ce676d24136e6efa932df8a4f3bf4801b89e1dd0/more_itertools/more.py) · [随附许可](data/six_added-list6-1.txt)

Visible regression from the maxsplit case in tests/test_more.py adapted to integer inputs. Additional controls and variants materialize the generator with list. Only one of the related functions at this commit is included. Both docstrings omitted. Unchanged generator behavior. The literal contract extractor sees an unknown first argument for the list wrapper and conservatively skips semantic retrieval.

## num6-1　tonyseek/python-base36　dumps

[父版本源码](https://github.com/tonyseek/python-base36/blob/9196cd6738132da54a3f5a86f114eff9ba177753/base36.py) · [修复提交](https://github.com/tonyseek/python-base36/commit/58e2884886314b115d857f2f73e797f061b44259) · [修复后源码](https://github.com/tonyseek/python-base36/blob/58e2884886314b115d857f2f73e797f061b44259/base36.py) · [随附许可](data/six_num-base36.txt)

Regression for zero from upstream test_base36.py test_dumps_and_loads_zero. Other assertions are additional signed and unsigned integer examples and type checks. These nonzero controls only cover preservation of existing behavior. Removed docstring. Localized the two unchanged module constants integer_types (Python 3 branch) and alphabet at the top of both functions to run without external definitions. Logic unchanged.

## text6-1　safl/yace　camelcase

[父版本源码](https://github.com/safl/yace/blob/a54c28982a48dfeb6a8c8237a7b0a318c043f22d/src/yace/emitters.py) · [修复提交](https://github.com/safl/yace/commit/215b6b26a3d92b3a44dfe94dc5cdde413fb7ae68) · [修复后源码](https://github.com/safl/yace/blob/215b6b26a3d92b3a44dfe94dc5cdde413fb7ae68/src/yace/emitters.py) · [随附许可](data/six_text-yace.txt)

Visible example adapted from the upstream commit description (_enum). Other examples are additional tests of symbol casing, including empty parts and repeated separators. The lowercase-first mode is only assessed for symbols that contain a word. Isolated function without docstrings, decorators, external type annotations or comments if present. Both versions have the same extraction.

## text6-2　EstrellaXD/Auto_Bangumi　get_group

[父版本源码](https://github.com/EstrellaXD/Auto_Bangumi/blob/99c8764484059e4ceed0915fbd1c3b06b240afff/backend/src/module/parser/analyser/raw_parser.py) · [修复提交](https://github.com/EstrellaXD/Auto_Bangumi/commit/07093dda8db3ed468322a47a8a55e806dd69f6eb) · [修复后源码](https://github.com/EstrellaXD/Auto_Bangumi/blob/07093dda8db3ed468322a47a8a55e806dd69f6eb/backend/src/module/parser/analyser/raw_parser.py) · [随附许可](data/six_text-Auto_Bangumi.txt)

New direct assertions derived from the documented regression when a title contains no brackets. Extra tests include nonempty titles without annotations. Isolated function without docstrings, decorators, external type annotations or comments if present. Both versions have the same extraction.

## 选择依据与局限

新项目分为文本工具、序列与数值、通用工具。优先可独立运行的纯函数。存在外部依赖无法导入、类实例环境无法还原、并非 Python 实现、未找到公开许可的候选不进入测试。数值转换筛选细节见 [记录](data/six_num-selection.txt)。pytoolz.interpose 使用本库 concat 和 itertools，boltons.split_iter 依赖判题器没有暴露的 callable 等环境，未采用。more-itertools 的同一提交还修复了邻近的两个生成器，只保留文件顺序第一项，避免同一修复重复计数。

所有保留用例只用于最终检查。序列题以 list 物化生成器，公开输入的最外层调用是 list，浅层类型提取器无法直接识别内部参数。遇到未知类型，S 组按冻结规则拒绝复用。数制转换题保留测试主要防止原功能退化。
