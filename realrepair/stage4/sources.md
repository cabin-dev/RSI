# 跨项目缺陷来源

原始函数与可见/隐藏用例的对应关系见 data 下的三份 JSON，test_source 注明了测试出处、去注解及自编变体等调整。各仓库许可亦存放于 data。以下均为本次通过 GitHub 检查的改动。

## alg-1　TheAlgorithms/Python

fix number_of_digits bug (#2301)

[旧版源码](https://github.com/TheAlgorithms/Python/blob/aa46639cbc7a147527bbaafb4c9b2590cc29f40c/maths/number_of_digits.py)　[修复提交](https://github.com/TheAlgorithms/Python/commit/d687030d9e582534c850493ebc8a22fb4cf1ec81)　[修复后源码](https://github.com/TheAlgorithms/Python/blob/d687030d9e582534c850493ebc8a22fb4cf1ec81/maths/number_of_digits.py)

## alg-2　TheAlgorithms/Python

Add doctests, type hints; fix bug for dynamic_programming/minimum_partition.py (#10012)

[旧版源码](https://github.com/TheAlgorithms/Python/blob/895dffb412d80f29c65a062bf6d91fd2a70d8818/dynamic_programming/minimum_partition.py)　[修复提交](https://github.com/TheAlgorithms/Python/commit/fa077e6703758afcae4f19347a4388b9230d568f)　[修复后源码](https://github.com/TheAlgorithms/Python/blob/fa077e6703758afcae4f19347a4388b9230d568f/dynamic_programming/minimum_partition.py)

## alg-3　TheAlgorithms/Python

fix: incorrect range detection in find_missing_number (#10361)

[旧版源码](https://github.com/TheAlgorithms/Python/blob/c9ba5e1b6f319e34815660542d8ca0c777c8008a/bit_manipulation/missing_number.py)　[修复提交](https://github.com/TheAlgorithms/Python/commit/3ecad36f92d26676cc73276553cd99763b025b33)　[修复后源码](https://github.com/TheAlgorithms/Python/blob/3ecad36f92d26676cc73276553cd99763b025b33/bit_manipulation/missing_number.py)

## alg-4　TheAlgorithms/Python

Fix bugs and add related tests (#2375)

[旧版源码](https://github.com/TheAlgorithms/Python/blob/472f63eaa52dee6e5ef0bdeb972664db5e1a8687/sorts/radix_sort.py)　[修复提交](https://github.com/TheAlgorithms/Python/commit/80daa5750a8e5ee6ffcbcad72b2b52540d0b502d)　[修复后源码](https://github.com/TheAlgorithms/Python/blob/80daa5750a8e5ee6ffcbcad72b2b52540d0b502d/sorts/radix_sort.py)

## django-4ead705c　django/django

Fixed #28502 -- Made stringformat template filter accept tuples

[旧版源码](https://github.com/django/django/blob/9229e005aaffc7d3a2015f7a23b1ba1de8d85b63/django/template/defaultfilters.py)　[修复提交](https://github.com/django/django/commit/4ead705cb3cf04bb7551ac037d1e11f682b62bcf)　[修复后源码](https://github.com/django/django/blob/4ead705cb3cf04bb7551ac037d1e11f682b62bcf/django/template/defaultfilters.py)

## django-e1d673c3　django/django

Fixed unescape_string_literal() crash on empty strings.

[旧版源码](https://github.com/django/django/blob/5d9c512e5b42e1c686300c214453bf0b820d7326/django/utils/text.py)　[修复提交](https://github.com/django/django/commit/e1d673c373a7d032060872b690a92fc95496612e)　[修复后源码](https://github.com/django/django/blob/e1d673c373a7d032060872b690a92fc95496612e/django/utils/text.py)

## django-670e8ab7　django/django

Fixed #2456 -- Added backslash escaping to addslashes, which is necessary once

[旧版源码](https://github.com/django/django/blob/93597d051d9ef8bcdf0ff6b9859406b73ab4f52c/django/template/defaultfilters.py)　[修复提交](https://github.com/django/django/commit/670e8ab7040b3cb1f04d72a76b2c1fc9a4b3f457)　[修复后源码](https://github.com/django/django/blob/670e8ab7040b3cb1f04d72a76b2c1fc9a4b3f457/django/template/defaultfilters.py)

## util-1　dgilland/pydash

Fix clamp() with lower bound greater than upper bound (#517)

[旧版源码](https://github.com/dgilland/pydash/blob/d39af6e34c3d424f39ae68a21fb0ea6a4ebd9400/src/pydash/numerical.py)　[修复提交](https://github.com/dgilland/pydash/commit/c4e6e42ab94604ebc74e71801992662d1ebba936)　[修复后源码](https://github.com/dgilland/pydash/blob/c4e6e42ab94604ebc74e71801992662d1ebba936/src/pydash/numerical.py)

## util-2　jpvanhal/inflection

fix: handle empty strings in lowercase camelize

[旧版源码](https://github.com/jpvanhal/inflection/blob/adf22ed832507f43c07aa53e0d92342f89dd7b49/inflection/__init__.py)　[修复提交](https://github.com/jpvanhal/inflection/commit/f06593039c0675f8c44b7981ffe0d707062e29ae)　[修复后源码](https://github.com/jpvanhal/inflection/blob/f06593039c0675f8c44b7981ffe0d707062e29ae/inflection/__init__.py)

## util-3　python/cpython

GH-44626, GH-105476: Fix `ntpath.isabs()` handling of part-absolute paths (#113829)

[旧版源码](https://github.com/python/cpython/blob/dac1da21218a406652b35919aa2118cc32d4c65a/Lib/ntpath.py)　[修复提交](https://github.com/python/cpython/commit/e4ff131e01184b68d868cfd241a03f8b7d2e0ff9)　[修复后源码](https://github.com/python/cpython/blob/e4ff131e01184b68d868cfd241a03f8b7d2e0ff9/Lib/ntpath.py)
