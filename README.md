# RSI

## 基于执行反馈与选择性遗忘的代码修复智能体

冻结 Qwen2.5-Coder-1.5B-Instruct，优化运行框架中的可执行编辑、检索得分和适用范围。本仓库包含《深度学习》课程第二项实验的代码、函数级数据、模型响应、逐步状态和复核脚本。模型权重和运行时另行下载。

### 先跑一次最小闭环

在解压后的仓库根目录运行。实测 Windows、CPython 3.10.20，不加 -O。离线模式只依赖标准库与附带的 PocketFlow。执行的是函数切片和模型生成代码，请使用无敏感文件、断网的隔离环境。AST 约束和三秒超时不提供系统级隔离。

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

### 复核完整实验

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

在线开发与留出评估使用同一批 23 题，7 × (23 + 23 + 6 + 4) = 392 条记录对应 33 个不同缺陷。固定复查时，选择性遗忘把 42 条独立源题检查中的错误放行从 6 次降到 0 次，整条停用也达到 0 次。前者保留了 beets 的一次直接复用，但基线也能生成同样的修改。没有观察到严格修复率提升。任务经过函数级适配，定向样本不属于随机盲测。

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
