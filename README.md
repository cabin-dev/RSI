# RSI 实验复现 · 基于执行反馈与选择性遗忘的代码修复智能体

本实验冻结 Qwen2.5-Coder-1.5B-Instruct，考察代码执行反馈能否改变智能体后续的编辑选择。更新对象是运行框架（Harness）中的可执行编辑、检索得分和适用范围。仓库保留函数级任务、模型响应、逐轮状态与评分记录。

## 下载与完整复现

1. [下载仓库 ZIP](https://github.com/cabin-dev/RSI/archive/refs/heads/main.zip)，完整解压到可写目录。在含有 `reproduce.py` 的目录中打开终端。
2. 使用 **Windows、CPython 3.10.20**（实测环境），保持断言开启，不加 `-O`。仅需 Python 标准库和随仓库提供的 PocketFlow，无需安装依赖、下载权重或配置 GPU。程序会执行历史函数和模型生成的代码，请在断网且无敏感文件的隔离环境运行。AST 检查和三秒超时无法提供系统级隔离。
3. 执行下列命令。完整回放需要几分钟，末尾出现 **`FULL PASS`** 表示回放及四份结构化结果的比对均通过。

```bash
python --version
python reproduce.py
```

[复现入口](reproduce.py) 先从空经验库开始执行五轮闭环，核对十份模型输出、规则变化与保留测试结果，再回放阶段六、七的完整评估，最后运行三项补充复核。默认使用存档的模型响应，重新执行候选代码、策略更新和测试。若要重新生成模型响应，见下文的本地推理步骤。

- 课堂快速演示可用 `python reproduce.py --quick`。它保留五轮闭环和三项复核，跳过阶段六、七的完整回放，结束标记为 `QUICK PASS`。
- 每次运行单独生成 `runs/trial-*/`（本轮决策和评分）与 `runs/verification-*/`（日志和复核结果）。中途失败时检查终端显示的日志路径。请勿在同一目录并发运行。
- [原实验版本 fb48757](https://github.com/cabin-dev/RSI/tree/fb487572191cdd151bdde6e5c90bbb9741e1571e) 保留供报告引用。复现下列补充分析请使用本页顶部的下载链接。

## 补充复核与判读

| 问题 | 脚本 | 可比对的参考结果 |
|---|---|---|
| 候选中是否存在能通过全部测试的修改？ | [audit_pool.py](verification/audit_pool.py) | [33 个缺陷的候选与实际选择](verification/expected/pool_by_task.csv) |
| 两次尝试的预算用在了哪些修改上？权限收窄有何代价？ | [audit_routes.py](verification/audit_routes.py) | [231 条策略与缺陷组合](verification/expected/routes.csv) · [权限审计](verification/expected/scope_audit.csv) |
| 改变复查反馈能否改变后续检索？ | [verify_feedback.py](verification/verify_feedback.py) | [逐轮状态复核与干预结果](verification/expected/feedback_check.json) |

[完整回放日志](verification/expected/full_replay.log) 记录阶段六、七的命令和输出。可核对 17 折、392 条决策、42 条源题检查和 925 个反馈配对与策略组合。运行时间随设备而变，程序只对三份 CSV 和一份 JSON 做内容比对，完整回放另由各阶段脚本逐项校验。

**候选与选择。** 七组策略在 33 个不同缺陷上严格修复的都是同样的 9 题。另有一题 `text6-2` 的 `rewrite` 可以通过全部测试，但选择性遗忘组的两次尝试只安排了 `util-2` 和 `insert`，正确候选没有进入尝试序列。无记忆组虽将 `rewrite` 排在第二位，却因首个候选 `insert` 通过公开测试而提前停止。保留测试只在决策完成后用于评分。这个例子说明公开测试通过仍可能掩盖错误选择。

**反馈与检索。** 固定第 3 轮复查前的状态，仅将两条复查结果从失败改为通过，`lib-1` 的适用范围就会从仅空串变为全部。原有 56 个决策位置上，选择性遗忘与保留全部经验的检索、尝试顺序和两次预算内选择均一致。追加一个带前导空格的 nanobot 输入后，真实复查会拒绝这条错误迁移，强制通过则仍会检索它。该输入仅用于事后验证机制，不计入修复率。

## 分步运行

### 先跑一次最小闭环

如需分别检查各环节，可在仓库根目录运行以下命令。

```bash
python run_loop.py
python check_run.py
```

第一条命令从空库出发，复用原始推理响应，重新执行旧函数与候选、提取编辑、执行延迟复查、改变权限并跨项目迁移。第二条命令比较最新一次运行和独立模型推理样例，运行目录也可作为第一个参数指定。评分文件不会用于更新规则。

| 轮次 | 任务 | 可核查的变化 |
|---|---|---|
| 1 | Requests | 公开失败后提取 lib-1，暂时开放 |
| 2 | Click | 两个本地候选均未通过，库中不增加规则 |
| 3 | Jinja | 决策前复查 Requests，两个反例使 lib-1 仅允许空串 |
| 4 | beets | 复用 lib-1，公开通过，保留检查 8/8 |
| 5 | nanobot | 复用 lib-1，公开通过，保留检查 6/8，严格失败 |

每次运行写到新的 runs/trial-* 目录。打开 [独立推理记录](example/decisions.json)，查看 events 数组中第 3 个事件的 policies.select.before、decision.review、after 和第 4 个事件的 decision.retrieved。再对照 [保留测试结果](example/audit.json)。[模型调用](example/calls) 包含本次独立推理的 10 份提示和原始输出。样例是原开发流第 11 至 13 题及定向四题中的前两题，不增加样本量。

### 单独回放阶段六、七

```bash
python run_loop.py --full
```

依次复核阶段六的潜在候选、延迟结果和压力检查，再重放阶段七的七组策略、17 折项目留出和反馈轮换，逐项比对原记录。全部运行需要启动较多独立解释器，通常需要几分钟。该命令不重新加载大模型。若需完整生成步骤，请在独立副本中查阅 [阶段六](realrepair/stage6/README.md) 和 [阶段七](realrepair/stage7/README.md)。

| 评估 | 任务数 | 七组严格成功数 |
|---|---:|---:|
| 按项目留出 | 23 | 各 6 |
| 既有外部项目，追加压力检查后 | 6 | 各 1 |
| 定向外部项目 | 4 | 各 2 |

[逐题结果](realrepair/stage7/run/decisions.csv) · [汇总](realrepair/stage7/run/summary.csv) · [权限审计](realrepair/stage7/run/memory.csv) · [轮换复查](realrepair/stage7/run/diagnostic.csv)

在线开发与留出评估使用同一批 23 题，7 × (23 + 23 + 6 + 4) = 392 条记录对应 33 个不同缺陷。固定复查时，选择性遗忘把 42 条独立源题检查中的错误放行从 6 次降到 0 次，整条停用也达到 0 次。两种策略也都拦下了 6 条本可通过的检查，其中 1 条原函数未通过。选择性遗忘保留了 beets 的一次直接复用，但基线也能生成同样的修改。没有观察到严格修复率提升。任务经过函数级适配，定向样本不属于随机盲测。

### 使用本地模型重新推理

Windows x64 下在仓库根目录用 PowerShell 运行。下载阶段需要网络，下载后可断网执行推理。命令使用校验过的 llama.cpp 和 Q4_K_M 模型。不同环境可能出现生成差异。

```powershell
& ./realrepair/fetch_runtime.ps1
python run_loop.py --infer realrepair/cache/runtime/llama-completion.exe realrepair/cache/coder.gguf
python check_run.py
```

### 代码与数据出处

- [最小入口](run_loop.py) 使用 [规则提取](realrepair/stage6/policy.py)、[编辑与推理](realrepair/stage5/engine.py)、[状态更新](realrepair/stage7/policy7.py) 和 [测试进程](realrepair/stage7/worker7.py)。完整评估由 [evaluate7.py](realrepair/stage7/evaluate7.py) 和 [diagnose7.py](realrepair/stage7/diagnose7.py) 完成。
- [PocketFlow](https://github.com/The-Pocket/PocketFlow/tree/f74d023f93607b8c3268133339a5e532a949898c) 用于完整开发流与各折重放，保留 [原许可](vendor/pocketflow/LICENSE)。最小入口直接调用同一个 step 函数。
- [Qwen 官方权重](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) 和 [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13494) 的下载与校验见 [脚本](realrepair/fetch_runtime.ps1)。
- 历史源码及许可随相应批次保存。参见 [前 10 题](realrepair/stage4/sources.md)、[中间 11 题](realrepair/stage5/sources.md)、[末两题](realrepair/stage5/probe/probe5-selection.txt)、[既有六题](realrepair/stage6/sources.md) 和 [定向四题](realrepair/stage7/README.md)。目录编号沿用实验时的相对路径，阶段三至五只保留复现所需的代码、数据和检查记录。
