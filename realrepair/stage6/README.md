# 第六阶段　修复经验何时值得保留

[技术报告](report.md) · [九组跨项目结果](run/summary_test.csv) · [开发库审计](run/memory.csv) · [六个新仓库的原始提交](sources.md) · [冻结协议](protocol.md)

## 快速检查

在仓库 realrepair/stage6 目录使用 CPython 3.10。实测 3.10.20、Windows CPU。只依赖 Python 标准库和仓库内已附的 PocketFlow。不要使用 -O。前两条命令检查日志和机制，无需运行候选。第三条会执行历史与生成的函数，并按缓存重放全部策略。开发集和新项目也可以分别加 --part dev 和 --part test 重放。

```bash
python verify6.py
python -m unittest test_policy -v
python verify6.py --replay
python evidence.py --verify
python stress6.py --verify
```

重放时请使用经过审查的隔离副本，关闭网络并避免在其中放入敏感文件。复用的 judge.py 对语法树、可用名称和属性有限制，通过独立的 Python -I -S 进程执行，超时三秒。该机制不提供系统级沙箱。不要直接执行陌生来源的数据或模型补丁。不同 Python 版本的错误文本和 AST 输出可能有差异。

## 完整重新推理

运行上级 fetch_runtime.ps1 可下载并核验 Windows 版运行时和模型。使用新目录 fresh 运行，保留原始 run。默认复用阶段五开发材料的 42 个同提示调用，--reinfer 让开发阶段也全部重新生成。命令如下。

```powershell
python generate.py dev ../cache/runtime/llama-completion.exe ../cache/coder.gguf --out fresh --reinfer
python policy.py dev --out fresh
python generate.py test ../cache/runtime/llama-completion.exe ../cache/coder.gguf --out fresh
python policy.py test --out fresh
python score.py dev --out fresh
python score.py test --out fresh
python score.py order --out fresh
python delay_study.py --out fresh
```

首次使用空目录。推理中断后相同参数可继续。重推理可能因平台和量化差异生成不同内容，查看 fresh 中的结果。verify6.py 验证随附的 run。fixtures.py dev 和 fixtures.py test 只在单独的副本里重新生成输入材料时需要。开发题的原始数据位于 stage4 和 stage5。测试题的数据位于本目录的 data。

## 消融设计

三位编号依次表示反事实贡献 C、语义约束 S、主动遗忘 F。1 表示启用，0 表示关闭。000 仍有记忆，按异常类型和参数位置可绑定性检索最早的其他项目经验。none 完全禁用记忆。三个开关全部开启为 111。

- 每题运行相同的旧函数，得到相同的公开错误。共享两种本地提议，第一种让模型提出入口插入，第二种让模型直接重写。两种调用都只看旧函数、题意、依赖、公开测试和原始错误，重写不见入口提议。沿用 Qwen2.5-Coder-1.5B-Instruct Q4_K_M，固定权重，温度 0，种子 11，生成上限 340 词元。没有再训练评分器。
- 在 PocketFlow 的 Episode 节点中，先复查到期记忆，后排序和选取补丁，再记录贡献并入库。Drain 节点在训练结束时补齐到期检查。入口修改公开通过、可重绑定且只引用形参和允许的名称，才能入库。各记忆组都执行相同的探索分支，入库机会相同。最终被选中的补丁与探索得到的候选分开记录。
- 有记忆入选时，两个位置为该记忆和新入口补丁。没有合适记忆时为新入口补丁和新整函数重写。遇到第一条公开通过即锁定，公开不过计失败。故记忆可能挤掉一次重写机会。每题预算相同指最多两个位置，反事实执行、延迟复查、共享预计算和保留评分的开销另计。
- 反事实比较同一题、同一断言，强制使用某条历史编辑与新入口提议的通过差。策略只在当前选择完成后更新。负值仍可在未来的后台复查中恢复。历史库不接受同仓库转移。S 只比较公开实参和预期返回值或异常的类型，不能理解语义全貌。F 仅根据同一源题的两条追加检查撤销已入库记录，归档可查。它不对当前已锁定补丁进行回滚。
- policy.py 为便于重复消融，对可绑定的候选执行一次共享的潜在结果预计算。完整候选表可能包含时间上更晚才产生的规则。choose 没有表参数，只能在当时已写入的活跃库中选择，当前的执行结果在选择后用于反馈。test_policy.py 检查截断未来样本不会改变已有选择。跨项目测试不写回。
- 函数严格成功要求可见和其余全部检查通过。开发库里错误经验的判定仅看该条经验在源题剩余审计检查上是否失败，和后续被其他任务误用是两种现象。bad_exposure 为逐步入库后的错误活跃条数之和，单位为条次。wrong_retrieval 是选取了源题审计失败的经验的次数，即使在目标上碰巧有用也计入。重排与随机抽取复查对只属敏感性分析。

## 复查证据

| 文件 | 对应问题 |
|---|---|
| frozen.json、test_lock.json、test_lock.sha256 | 推理前的开发库、算法、方案和新输入是否一致。本地摘要不等于外部预注册 |
| stream_*.json、checks_*.json | 策略实际可见的字段、旧代码失败和参考通过预检 |
| run/calls、../stage5/run/calls | 原始模型提示和输出，本阶段 16 份新增，42 份复用 |
| run/local_*.json | 本地执行的插入、重写、判定和来源 |
| run/locked_*.json | 经验内容、潜在结果、逐轮筛选原因、配对增益、归档与每组选择 |
| run/audit_*.json | 已锁定文件摘要和保留检查结果 |
| run/memory.csv、run/delay_sensitivity.csv | 终态错误、有效条数、误删和复查抽样敏感性 |
| run/summary_*.csv、run/decisions_*.csv | 首次与两次预算、逐题结果、实际选择路径 |
| run/paired_*.csv | 相对完整方案的配对胜、负、平和精确检验 |
| run/order_runs.csv、run/order_summary.csv | 30 次开发顺序重排的逐次与汇总结果 |
| run/timeline.csv、run/counterfactual.csv | 每个开发步的活跃、入库、归档、实际配对收益及累计贡献 |
| run/retrieval.csv、run/factorial.csv | 跨项目检索候选的过滤原因和三开关平均边际差值 |
| run/stress.json | 观察主结果后增加的 24 条边界检查及原选择的复查结论 |

## 对结果的交叉检查

evidence.py 把政策执行日志摊平成表。每个开关的平均边际差值是其余开关四种设置下的开减关再取平均，不包含 none。该数值有交互作用，不能相加当成总收益。retrieval.csv 中选中标记为 0 的列出了同库候选的潜在执行结果，不计入正式得分。受命令参数和平台影响，推理耗时不用于比较。

stress6.py 是事后补充分析，按已有补丁复查全部 6 个上游版本的 24 条新输入。只对主实验已通过的锁定补丁追加测试，未通过者仍计失败，既不改选也不写回。delay_study.py 在每条开发集已入库经验的源题上枚举全部两两复查组合，考察固定测试集下发现错误的概率。两项均不参与主结果的计算。
