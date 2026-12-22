# 第七阶段　上下文感知的选择性遗忘

[技术报告](report.md) · [七组汇总](run/summary.csv) · [逐次选择](run/decisions.csv) · [错误存量与放行](run/memory.csv) · [轮换复查](run/diagnostic.csv)

在 realrepair/stage7 下用 CPython 3.10.20 执行。依赖 Python 标准库、仓库附带的 PocketFlow 和前几阶段脚本及原始缓存。不要加 -O。实测 Windows CPU。以下第一条快速验证日志与策略不变量，后四条顺序重放，不需要联网、GPU 或模型权重。

```bash
python -m unittest test_policy7 -v
python infer7.py --replay
python policy7.py --verify
python evaluate7.py --verify
python diagnose7.py --verify
```

后四条会运行仓库附带的历史函数、模型候选和测试。请在无敏感文件、断网的隔离环境重放。worker7.py 沿用上级 judge.py 的 AST 限制、独立解释器和三秒超时，仅额外允许 rfind、isspace。它没有操作系统级隔离能力。不要向它提交不可信代码。

## 重新生成

在独立副本中执行，以保留原始证据。第六阶段的预计算表为输入，可先在 ../stage6 下用 python verify6.py --replay 重建核对。若需完整推理，按上级 fetch_runtime.ps1 下载本地运行时和模型后在本目录执行以下命令。第一条仅将副本中的 run 改名备份，目录存在时请改用另一份干净副本。

```powershell
Rename-Item -LiteralPath run -NewName run_original
python infer7.py ../cache/runtime/llama-completion.exe ../cache/coder.gguf
python policy7.py
python evaluate7.py
python diagnose7.py
```

使用 llama.cpp 和冻结的 Qwen2.5-Coder-1.5B Q4_K_M，温度 0，种子 11，输出上限 340 tokens。推理前检查模型和可执行文件的 SHA256，命令参数见 [engine.py](../stage5/engine.py)。原始记录在 [run/calls](run/calls)，每题两个提示，均含同一条原始失败。固定模型只做推理，优化发生在 Harness 的规则权限和历史得分。不同硬件可能不能复现完全相同的字符串。测试程序有原实验的结果断言，变更模型后请分开比较输出。

## 新增数据与适配

- [beetbox/beets 的修复提交](https://github.com/beetbox/beets/commit/7cfc39ea27c0c9c1bc357bf32a446920957bc402) · [旧版](https://github.com/beetbox/beets/blob/af65c6d70715e5b828f8a380bd8f52c416a9b087/beets/dbcore/types.py) · [新版](https://github.com/beetbox/beets/blob/7cfc39ea27c0c9c1bc357bf32a446920957bc402/beets/dbcore/types.py) · `parse`
- [HKUDS/nanobot 的修复提交](https://github.com/HKUDS/nanobot/commit/4cbd8572504320f9ef54948db9d5fbbca7130e68) · [旧版](https://github.com/HKUDS/nanobot/blob/4c75e1673fb546a9da3e3730a91fb6fe0165e70b/nanobot/channels/discord.py) · [新版](https://github.com/HKUDS/nanobot/blob/4cbd8572504320f9ef54948db9d5fbbca7130e68/nanobot/channels/discord.py) · `_split_message`
- [pygments/pygments 的修复提交](https://github.com/pygments/pygments/commit/8d4e38a8a803872a1ab7f60465814305b826178f) · [旧版](https://github.com/pygments/pygments/blob/5ee4d094e7588183542b8d2fe99ffe3688eb5757/pygments/lexers/text.py) · [新版](https://github.com/pygments/pygments/blob/8d4e38a8a803872a1ab7f60465814305b826178f/pygments/lexers/text.py) · `analyse_text`
- [mahmoud/boltons 的修复提交](https://github.com/mahmoud/boltons/commit/766b5547392fe8d54c1e000098499dc556bb5cb7) · [旧版](https://github.com/mahmoud/boltons/blob/8a2a93d8213e1fa4da30c8167ab1a18caad17a17/boltons/strutils.py) · [新版](https://github.com/mahmoud/boltons/blob/766b5547392fe8d54c1e000098499dc556bb5cb7/boltons/strutils.py) · `bytes2human`

[任务清单](data/tasks.json) 保存父提交、修复提交、文件路径、适配后两版函数和自编测试。许可文本在 data 下同任务 ID 的 txt 中。题目按行为定向挑选，前两题测试空串返回空列表的迁移，后两题考察不同输出类型和数值边界。它们来自此前未用于建库的仓库。看过修复内容和模型输出后才完成策略实现，结论属探索性。不能排除预训练已覆盖这些代码。

- beets 将实例字段 delim 或 delimiter 显式作为默认逗号的参数，旧版 self.null 在切片中置为 []。仅测试字符串和非空分隔符，未覆盖异常分支和真实数据库对象。上游还改了字段名，本实验只研究空输入行为。
- nanobot 把两版的 MAX_MESSAGE_LEN 以 2000 代入，长消息测试传入较小上限，保留分段逻辑。空串和行首分隔符涉及不同路径。
- Pygments 提取 GroffLexer.analyse_text 并去掉类缩进，不依赖装饰器，未覆盖所有短字符串。
- boltons 将原单位边界和范围表移入函数，移除含答案的文档字符串，将 format 改写为同精度的 f-string，两版作相同变换。
- 旧版均须公开失败，参考修复均须通过 9 条检查。没有运行仓库完整测试。使用 Python 的 assertEqual 语义，不能排除所有类型等价或未覆盖分支。

## 数据流与口径

1. [infer7.py](infer7.py) 预检后仅导出公开字段。调用阶段六生成器，保存模型输出和执行结果。预检能读取上游程序，推理提示不能读取参考实现和隐藏断言。
2. [policy7.py](policy7.py) 复用阶段六的候选、延迟结果、类型筛选和反事实计分。开发流逐题在第 i+2 题开始时复核第 i 题。排名之前只读历史状态，提交后才更新贡献。所有组后台探索相同。新增项目及旧六题不互相写回。17 折均剔除目标项目的全部题目后再重建状态，不使用完整开发库的最终得分。逐次排名、更新和迁移补丁见 [locked.json](run/locked.json)。
3. none 无经验，keep 不遗忘，global 整条停用，block 只封已失败分组，select 仅在有失败时收缩为正例分组减反例分组，select_noC 和 select_noS 分别去掉反事实贡献和类型约束。两种收缩策略均拒绝未知分组。去 S 后仍然分桶，异常和参数数量等基础条件继续生效。
4. [evaluate7.py](evaluate7.py) 读取固定选择后评分。旧六题 base 使用阶段六原测试，strict 增加每题四条压力检查。其余批次 strict 包括公开、延迟和所有保留检查。reused 指由记忆直接提交且严格通过。calls 是按需执行的前台模型调用推算，未包括建库探索和离线评分。在线和分折用的是同一批 23 题。392 条决策来自 7 组乘以 56 次任务评估，涉及 33 个不同缺陷。开发组和旧六题不是新的盲测。
5. [源题检查](run/source_checks.csv) 的策略列只表示权限，不含类型筛选、排序、跨项目限制。源题检查失败代表补丁未解决全部问题，不必然是新引入的错误。复查轮换只重算单规则权限，不重新训练。先固定选择，再用 [diagnose7.py](diagnose7.py) 对照旧函数结果。causal 是事后追加的原版对照，仅对收缩后的成功证据加限制，不是第八组跨项目结果。详见 [逐轮诊断](run/diagnostic_detail.csv) 和 [原版执行记录](run/originals.csv)。
