# Agent Eval Loop

度量 Coding Agent 说"做完了、测试都过了"值多少信任：每加一层检查，漏掉的问题少多少、成本多多少。
完整设计见 [BRIEF.md](BRIEF.md)，各阶段汇报在 [checkpoints/](checkpoints/)。

## 准备

需要 Docker 和 Python 3.12+。

```bash
make setup    # 拉 benchmark submodule，建本地 .venv
make images   # 构建三个固定版本的沙箱镜像
make test     # 单元测试 + 离线 Docker 冒烟测试，不调用模型
```

调用被测 Agent 的实验需要 API key：`cp .env.example .env`，填 `ANTHROPIC_API_KEY`。
`.env` 不进 git；只有 `.env.example` 里列出的两个变量会传进 Agent 沙箱。

## 目录

| 目录 | 内容 |
|---|---|
| `harness/` | 沙箱执行（`sandbox.py`）、benchmark 完整性校验、JSONL 运行日志、QuixBugs 运行器；阶段 1 的可见/隐藏划分（`split.py`）、变异体（`mutants.py`）、E1（`e1.py`、`e1_report.py`）、A2（`a2.py`） |
| `oracles/` | L2 性质测试和差分测试，每题一个文件，规则见 [oracles/README.md](oracles/README.md) |
| `verifier/` | Dafny verify / audit 运行器与冒烟样例 |
| `agent/` | 被测 Agent（`claude --bare -p`）的调用封装和校准脚本 |
| `docker/` | 三个沙箱镜像：Python 测试、Dafny、被测 Agent |
| `benchmarks/` | 只读的 benchmark（git submodule），版本固定在 `pins.json`；`derived/` 放冻结的划分和参考实现问题清单，`track_a_mutants/` 放变异体池和 A2 |
| `results/` | 每次运行一个 JSONL 日志 + CSV 汇总（`raw/` 不进 git） |
| `tests/` | 本项目自己的测试 |

## 规则

- benchmark 只读：沙箱以只读方式挂载，每次运行前校验 commit 和工作区无改动。
- 每次运行写一个新的 JSONL 文件：第一行记录全部版本和参数，最后一行 `run_end`；缺 `run_end` 的是中断的运行。
- 会花模型费用的实验先报预算，确认后才跑。
