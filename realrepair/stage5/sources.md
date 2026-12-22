# 新项目历史版本与测试依据

主样本共 11 个函数。GitHub 的历史提交、直接父提交、两版文件和函数位置已经独立复核，详见 [source_check.json](source_check.json)。移除文档、NumPy 装饰器和 Rich 的外部注解后，两侧函数与对应上游代码的语法树一致。测试含改编的上游回归与自行构造的边界输入。预检仅表明这些输入区分了旧版和参考修复，不代表完整项目验收。

## lib-1　psf/requests　parse_header_links

[父版本](https://github.com/psf/requests/blob/af9dd61fcba5a1d0b3f75abf5499f6e1f845349c/requests/utils.py#L745) · [修复提交](https://github.com/psf/requests/commit/965ada6f660a423ec259fe3ad12d24022a55d37b) · [修复后](https://github.com/psf/requests/blob/965ada6f660a423ec259fe3ad12d24022a55d37b/requests/utils.py#L745)

Function extracted with its docstring removed. The module dependency re is provided by the judge. New unit assertions based on the empty-header bug reported in the commit, plus valid Link headers. No upstream tests in this commit.

## lib-2　pallets/click　make_default_short_help

[父版本](https://github.com/pallets/click/blob/f1a846081b241c742c9700354ebe16f56c1c28fc/click/utils.py#L99) · [修复提交](https://github.com/pallets/click/commit/579262766b1e57d8b2dcca0607e8e8f665950b00) · [修复后](https://github.com/pallets/click/blob/579262766b1e57d8b2dcca0607e8e8f665950b00/click/utils.py#L99)

Original function including control flow and signature unchanged. tests/test_commands.py upstream special_chars regression converted to a direct function call. Retained cases are new.

## lib-3　pallets/jinja　do_filesizeformat

[父版本](https://github.com/pallets/jinja/blob/898975dd5d02fcbc13dbe19ff65a50b43820df1a/jinja2/filters.py#L340) · [修复提交](https://github.com/pallets/jinja/commit/7d268bef0e8f3f12c0acb90f30d67726a3e3f261) · [修复后](https://github.com/pallets/jinja/blob/7d268bef0e8f3f12c0acb90f30d67726a3e3f261/jinja2/filters.py#L340)

Function extracted with its docstring removed. Tested under Python 3 using nonnegative byte counts. jinja2/testsuite/filters.py::test_filesizeformat_issue59 (3000 bytes) converted to a direct call. Other checks combine upstream examples and new inputs.

## lib-4　Textualize/rich　escape

[父版本](https://github.com/Textualize/rich/blob/1d5152ef52438f77db1d543beb03e972aa465962/rich/markup.py#L49) · [修复提交](https://github.com/Textualize/rich/commit/4b1293e00dc49513b8678be8d0ba51b50c5e0453) · [修复后](https://github.com/Textualize/rich/blob/4b1293e00dc49513b8678be8d0ba51b50c5e0453/rich/markup.py#L49)

Removed both docstrings and unavailable _EscapeSubMethod and Match[str] annotations. Joined the multiline signature. The upstream change is in the regex used as a default parameter. tests/test_markup.py::test_escape uses [@foo] as a regression. Retained checks include the other upstream @ case, existing controls and new variants.

## math-1　keon/algorithms　search_range

[父版本](https://github.com/keon/algorithms/blob/fd86fd1e8a1ca585562382db59603ece58a31112/algorithms/search/search_range.py#L12) · [修复提交](https://github.com/keon/algorithms/commit/e24247fb1455bc2d1ddfcd5d8923f9a35cd2a27a) · [修复后](https://github.com/keon/algorithms/blob/e24247fb1455bc2d1ddfcd5d8923f9a35cd2a27a/algorithms/search/search_range.py#L12)

Extracted function only, excluding its type docstring. Visible case adapted from the added regression in tests/test_search.py (test_search_range). Additional checks constructed from the API contract.

## math-2　keon/algorithms　limit

[父版本](https://github.com/keon/algorithms/blob/c12305ca4ba67d06b6448fb9be17f592a93e56e3/algorithms/arrays/limit.py#L16) · [修复提交](https://github.com/keon/algorithms/commit/a3109408486ad22ddb563e6cd2f5b0921233543c) · [修复后](https://github.com/keon/algorithms/blob/a3109408486ad22ddb563e6cd2f5b0921233543c/algorithms/arrays/limit.py#L16)

Extracted function only. No change to the function. Visible case adapted from algorithms/arrays/limit.py module example (ex). Additional checks constructed from the API contract.

## math-3　numpy/numpy　base_repr

[父版本](https://github.com/numpy/numpy/blob/75bf3e148f9d5061cce99805f41d6d3bef98bb4b/numpy/_core/numeric.py#L2133) · [修复提交](https://github.com/numpy/numpy/commit/77e0c6b661c16e0bbecba13486f4b127ecdac38b) · [修复后](https://github.com/numpy/numpy/blob/77e0c6b661c16e0bbecba13486f4b127ecdac38b/numpy/_core/numeric.py#L2133)

Removed @set_module decorator and function docstring. This evaluation covers built-in integers only. Visible case and (0, 2, 1) adapted from numpy/_core/tests/test_numeric.py, TestBaseRepr.test_zero. Remaining checks cover ordinary inputs and edge cases from the specification and release note.

## math-4　fitnr/convertdate　leap

[父版本](https://github.com/fitnr/convertdate/blob/07f65691d83f775291bd491864e5cfe6775775c1/src/convertdate/julian.py#L38) · [修复提交](https://github.com/fitnr/convertdate/commit/c63f4eb5e73e09a3485682cbf53523ce9ea2018c) · [修复后](https://github.com/fitnr/convertdate/blob/c63f4eb5e73e09a3485682cbf53523ce9ea2018c/src/convertdate/julian.py#L38)

Extracted function only. No change to the function. New assertions for the Julian calendar regression in convertdate issue #43. Use Boolean identity to enforce the return type. Astronomical numbering follows julian.py documentation.

## txt-1　okunishinishi/python-stringcase　alphanumcase

[父版本](https://github.com/okunishinishi/python-stringcase/blob/cc7d5eb58ff4a959a508c3f2296459daf7c3a1f2/stringcase.py#L234) · [修复提交](https://github.com/okunishinishi/python-stringcase/commit/fdf27a6734482564747138bdf7a351d482a20ea9) · [修复后](https://github.com/okunishinishi/python-stringcase/blob/fdf27a6734482564747138bdf7a351d482a20ea9/stringcase.py#L234)

Isolated the top-level function. Omitted docstrings, blank lines and comments where applicable. Study-designed tests for the Python 3 return-type regression in this commit. The visible type check avoids a process-specific object address in failure messages.

## txt-3　pydantic/pydantic　to_snake

[父版本](https://github.com/pydantic/pydantic/blob/2ccf1c34170ddeed169fcd0f272e6451b6f321c7/pydantic/alias_generators.py#L33) · [修复提交](https://github.com/pydantic/pydantic/commit/e6798c7b3b6fabc43cf2d88346bb8cf0ca1c1091) · [修复后](https://github.com/pydantic/pydantic/blob/e6798c7b3b6fabc43cf2d88346bb8cf0ca1c1091/pydantic/alias_generators.py#L33)

Isolated the top-level function. Omitted docstrings, blank lines and comments where applicable. tests/test_utils.py in the fix commit adds the visible CAMELToSnake case. Retained cases include study-designed variants.

## txt-4　andialbrecht/sqlparse　remove_quotes

[父版本](https://github.com/andialbrecht/sqlparse/blob/893d7b2e8075d6867d8a9b377faba7786f28f66d/sqlparse/utils.py#L54) · [修复提交](https://github.com/andialbrecht/sqlparse/commit/c1a597ee6e8e22c94ca5bdfa1c6665453e0d2c25) · [修复后](https://github.com/andialbrecht/sqlparse/blob/c1a597ee6e8e22c94ca5bdfa1c6665453e0d2c25/sqlparse/utils.py#L54)

Isolated the top-level function. Omitted docstrings, blank lines and comments where applicable. tests/test_utils.py::test_remove_quotes, subsequent commit https://github.com/andialbrecht/sqlparse/commit/4235eb89a904216aef9d9ef36a0381be885c87a9. The visible backtick case is upstream. Retained cases include study-designed variants.

## 采集与重复样本

三个收集任务分别查找通用库、数学函数与文本工具的非安全类历史缺陷。两个任务分别取到了 Rich 同一函数的不同修复，按方案保留 lib-4，另一个 [txt-2](https://github.com/Textualize/rich/commit/193903dff5a2a5fb4f84eb9a9fba0f555f6101de) 在 excluded/rich.json 留档，未交给模型。授权文本在 data 中。

数据行保留英文提示、抽取方式、历史函数和官方修复、公开输入、保留断言及测试来源。开发样本链接见 [第四阶段来源](../stage4/sources.md)。
