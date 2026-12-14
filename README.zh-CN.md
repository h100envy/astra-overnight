[English](README.md) | **中文**

![Astra Overnight：深色终端，四角色循环、24 小时期限和 272K 价格悬崖](assets/banner.svg)

# Astra Overnight

[![License: MIT](https://img.shields.io/badge/license-MIT-2f9e44)](LICENSE)
![model: gpt-6.3-astra](https://img.shields.io/badge/model-gpt--6.3--astra-0d1117)
![persistent: 24h](https://img.shields.io/badge/persistent-24h-1f6feb)
![context: 1.05M in / 128K out](https://img.shields.io/badge/context-1.05M%20in%20%2F%20128K%20out-6e7681)

Astra Overnight 是 [@h100envy](https://x.com/h100envy) 的文章 [I Turned GPT-6.3 Astra Into a 24-Hour Autonomous Dev Team (Full Setup)](https://x.com/h100envy/status/2132153545310736402) 的配套仓库，用来整份复制进你自己的项目。把这些文件放进仓库后，GPT-6.3 Astra（`gpt-6.3-astra`）会以四个角色——架构师、实现者、验证者、审查者——在持久模式里工作最多 24 小时，只在隔离分支上提交，并带有美元上限和 600 行 diff 上限。一个切片只有在 `EVIDENCE.md` 里写了命令、退出码和输出尾部之后，才算完成。

[快速开始](#快速开始) · [你会得到什么](#你会得到什么) · [文件树](#文件树) · [循环](#四角色循环) · [规格](#规格) · [272K 悬崖](#272k-价格悬崖) · [护栏](#护栏) · [常见问题](#常见问题)

## 快速开始

需要 Python 3.10 或更新版本。在仓库根目录执行。先在环境里导出 `OPENAI_API_KEY`（脚本只读这个环境变量，没有密钥参数）：

```bash
pip install -r requirements.txt
cp tasks/feature-ship.md TASK.md
python run_astra.py --task TASK.md --max-usd 25
```

第三条命令之前先改 `TASK.md`。`--max-usd 25` 是你自己定的上限；估算金额超过它时，脚本会取消这次后台运行。不需要密钥、也不会调用 API 的预览：

```bash
python run_astra.py --dry-run
```

一次运行开始时，把 `templates/*.md` 复制到仓库根目录。这四个角色填写的就是这些空模板。启动前可以先算价格：

```bash
python scripts/cost_calc.py --input 271000 --output 8000
```

## 你会得到什么

- `AGENTS.md` — 四角色循环、硬性限制和上下文规则。它是被缓存的前缀。多次运行之间保持字节完全一致。
- `TASK.md` 和 `tasks/` — 三种任务：交付功能、加固测试、打磨 UI。`TASK.md` 的初始内容就是 `tasks/feature-ship.md` 的副本。
- `templates/` — 空的 `PLAN`、`EVIDENCE`、`PROGRESS`、`BLOCKED`、`FOLLOWUPS` 和 `PR_DESCRIPTION`。运行前复制到仓库根目录。
- `run_astra.py` — 持久模式启动器。期限 `24h`，托管时钟工具，不设置推理力度，`background=True`。每 60 秒轮询一次，用 `response.usage` 估算美元，并在超过 `--max-usd` 时取消。
- `scripts/cost_calc.py` — 计算 N 个输入 / 缓存 / 输出 token 的费用，在输入超过 272K 时警告，并打印 271K 与 273K 的对照。
- `guardrails/` — 提交前闸门、600 行 diff 上限、Codex 配置、命令白名单。
- `scripts/setup-worktree.sh` — 执行 `git worktree add ../astra-run -b astra/<时间戳>` 并安装这些钩子。
- `mcp.json` — filesystem、git、fetch、Playwright 和 sequential-thinking。把 `/path/to/your/repo` 换成你的路径。
- `prompts/master-prompt.txt` — 在 Codex 里手动打开持久模式时的开场提示（∞ 按钮或 `/persistent`）。API 启动器不需要它：它把 `AGENTS.md` 作为 `instructions`，把任务文件作为 `input`。
- `examples/` — 给一个小型 Express API 加速率限制的示例输出。

## 文件树

```
.
├── .gitignore
├── AGENTS.md
├── LICENSE
├── README.md
├── README.zh-CN.md
├── TASK.md
├── assets/
│   └── banner.svg
├── examples/
│   ├── EVIDENCE.md
│   ├── PR_DESCRIPTION.md
│   └── TASK.md
├── guardrails/
│   ├── allowlist.txt
│   ├── codex-config.toml
│   ├── diff-cap.sh
│   └── pre-commit
├── mcp.json
├── prompts/
│   └── master-prompt.txt
├── requirements.txt
├── run_astra.py
├── scripts/
│   ├── cost_calc.py
│   └── setup-worktree.sh
├── tasks/
│   ├── feature-ship.md
│   ├── test-hardening.md
│   └── ui-polish.md
└── templates/
    ├── BLOCKED.md
    ├── EVIDENCE.md
    ├── FOLLOWUPS.md
    ├── PLAN.md
    ├── PR_DESCRIPTION.md
    └── PROGRESS.md
```

## 四角色循环

`AGENTS.md` 是合同。每个角色开始时先读上一个角色写下的文件。不允许声称自己还记得更早的步骤。

```mermaid
flowchart TD
  A["架构师：写 PLAN.md"] --> I["实现者：只做一个切片"]
  I --> V["验证者：测试、lint、类型检查"]
  V -->|失败，最多 3 次| I
  V -->|三次仍失败| B["BLOCKED.md"]
  V -->|通过| R["审查者：冷读 diff"]
  R -->|具体修改意见| I
  R -->|通过| C["提交：slice N"]
  C --> P["PROGRESS.md"]
  P --> A
```

架构师把工作切成每片最多 150 行改动的 diff，每一片有一条会通过或失败的验收命令。实现者只做这一片。验证者把命令、退出码和最后 20 行输出贴进 `EVIDENCE.md`。审查者冷读 diff：范围、安全、测试是否真的断言了行为、没有密钥、没有死代码。然后在工作分支上以 `slice N: <goal>` 提交这一片。

到达期限的 75% 时，不再开新切片。收尾、重跑整套测试、写报告。模型靠时钟工具看到这条线。

## 规格

以下数字来自 OpenAI 2026 年 12 月 11 日的发布材料。基准分数均为厂商报告。

| 项目 | 值 |
|------|------|
| API 模型 id | `gpt-6.3-astra` |
| OpenRouter id | `openai/gpt-6.3-astra` |
| 上下文 | 输入 1.05M / 最大输出 128K |
| 每 1M token 价格，输入不多于 272K | 输入 $8 / 缓存 $0.40 / 输出 $40 |
| 每 1M token 价格，输入超过 272K | 输入 $16 / 缓存 $0.80 / 输出 $60，整次请求按此计费 |
| 缓存写入 | 每 1M $20（30 分钟）或每 1M $40（12 小时） |
| Batch | 0.5× |
| Fast | 2×。不要用。 |
| 推理力度 | `low`、`medium`、`high`、`xhigh`、`max`。持久模式里不要设置。 |
| 持久模式（beta） | 期限 `"24h"`（唯一支持的值）、托管时钟工具、`background=True`、不设置力度 |
| 已移除 | Pro 模式和 Ultrafast 档 |
| 在哪里可用 | 付费方案上的 ChatGPT 和 Codex，以及付费 API。不在 Free 方案里。 |
| Codex 开关 | ∞ 按钮，或 `/persistent` |
| 速率限制，Build | 5,000 RPM / 1M TPM |
| 速率限制，Launch | 10,000 RPM / 4M TPM |
| 速率限制，Grow | 15,000 RPM / 40M TPM |
| Terminal-Bench 4.1（厂商报告） | 67.3%，每任务 $4.40；Fable 5.2 为 65.8%，每任务 $49.98（便宜 11.4 倍） |
| 困难开放数学题（厂商报告） | 持久模式 78.5%，不用持久模式时 67.3% |
| KernelGen 1P（厂商报告） | 持久模式 76.5%，不用持久模式时 60.8% |

OpenAI 指出，该模型「更有可能在出现警告后继续执行，或采取超出用户要求的行动」。所以循环把警告、失败的检查或权限询问当成停止信号，记入 `BLOCKED.md`。下面五层护栏是这套配置的一部分。

## 272K 价格悬崖

输入 token 在 272,000 及以下时，输入价格是每 1M $8。超过 272,000 个输入 token 后，整次请求改为每 1M 输入 $16、每 1M 缓存 $0.80、每 1M 输出 $60。更高的价格不只加在超出的那一段上。这次请求里的每一个 token 都会被重新计价。刚好 272,000 仍按标准价格。

| 输入 token | 计价 | 输入费用 |
|-----------:|------|--------:|
| 271,000 | 标准价，每 1M $8 | $2.168 |
| 273,000 | 悬崖价，整次请求每 1M $16 | $4.368 |

多出来的这 2,000 个 token 增加了 $2.200。按标准价，2,000 个 token 是 $0.016。另外的 $2.184 是你已经发出去的 token 被重新计价。缓存和输出跟同一条线一起变：缓存从每 1M $0.40 变成 $0.80，输出从每 1M $40 变成 $60。缓存写入仍是每 1M $20（30 分钟）和每 1M $40（12 小时）。

```bash
python scripts/cost_calc.py --input 271000
python scripts/cost_calc.py --input 273000
```

第二条会打印警告。两条都会打印 271K 与 273K 的对照。

一次 24 小时运行里，按这个顺序控账单：

1. **缓存前缀。** `run_astra.py` 每次都把未改动的 `AGENTS.md` 作为 `instructions` 发送。缓存输入是每 1M $0.40，比 $8 便宜 20 倍。如果还想命中缓存，运行之间不要改 `AGENTS.md`。
2. **在大约 200K 处压缩。** 做完的切片先摘要进 `PROGRESS.md`，再丢掉原始细节，这样提示词会停在 272K 以下。200K 是你的触发线，不是账单线。
3. **按路径和行范围读代码。** 不要把整个目录倒进提示词。
4. **限制输出。** 最大输出是 128K token，每 1M $40；越过悬崖后是每 1M $60。要的是 diff 和证据，不是把仓库重写一遍。
5. **不紧急的工作走 Batch。** Batch 是 0.5×。给 `scripts/cost_calc.py` 加上 `--batch` 可以看到这个数字。正在跑的启动器是实时持久模式，不用 Batch。
6. **不要用 Fast。** Fast 是 2×。启动器不会打开它。`scripts/cost_calc.py --fast` 会按 2 倍计价并给出警告。

## 护栏

五层。在一台没有生产环境凭据的机器上全部用上。

1. **隔离分支和工作树。** 那个检出目录里不要放生产环境凭据。

   ```bash
   bash scripts/setup-worktree.sh
   ```

   它会执行 `git worktree add ../astra-run -b astra/$(date +%Y%m%d-%H%M)`，并把钩子装进这个工作树。提交只发生在这条分支上。`AGENTS.md` 禁止推送到 main、禁止强推、禁止改写历史。

2. **命令白名单。** `guardrails/allowlist.txt`：

   ```
   npm test
   pytest
   git diff
   git status
   git add
   git commit
   ruff
   eslint
   tsc
   ```

   把 `guardrails/codex-config.toml` 合并进你的 Codex 配置：

   ```toml
   model = "gpt-6.3-astra"
   sandbox_mode = "workspace-write"
   approval_policy = "on-request"
   ```

   `on-request` 表示白名单之外的命令会来问你。循环的规则是停掉那条路径，记入 `BLOCKED.md`，然后去做下一个互不依赖的切片。

3. **硬性花费上限。** 在 API 账户上设预算，再给启动器一个更低的上限。`--max-usd` 会在 `response.usage` 的估算超过它时取消这次后台响应。估算包含 272K 整单计价、缓存输入、输出，以及 usage 里报告的缓存写入。响应里还没有 `usage` 时，估算是 $0，上限不会触发。这是估算，不是账单。

4. **提交前闸门。** 存在 `package.json` 时，`guardrails/pre-commit` 会跑 `npm run lint`、`npm run typecheck` 和 `npm test`。存在 `pyproject.toml` 时，会跑 `ruff check .` 和 `pytest`。失败时打印 `Gate failed: fix before committing.` 并以退出码 1 结束。

5. **Diff 大小检查点。** `guardrails/diff-cap.sh` 把 `git diff --shortstat main...HEAD` 的新增行和删除行加在一起。超过 600 行时打印 `Diff N lines > 600: human review required` 并以退出码 1 结束。`AGENTS.md` 写的是同一件事：停下来，请人来看。

`mcp.json` 是本地客户端的工具清单。把两处 `/path/to/your/repo` 换成你的路径，再让客户端读取它。UI 打磨任务 `tasks/ui-polish.md` 使用其中的 Playwright 服务器，并检查 375px、768px 和 1440px。

手动开 Codex 会话：填好 `prompts/master-prompt.txt` 里的 `GOAL` 和 `ACCEPTANCE`，用 ∞ 按钮或 `/persistent` 打开持久模式，然后粘贴这段提示。不要设置推理力度。

## 常见问题

**Free 方案能跑吗？**
不能。该模型在付费方案的 ChatGPT 和 Codex 里，以及付费 API 里。不在 Free 方案里。

**为什么不设置推理力度？**
持久模式不设置力度。其他地方可用的档位是 `low`、`medium`、`high`、`xhigh` 和 `max`。`run_astra.py` 不会发送 `effort` 字段。`"24h"` 是唯一支持的期限。

**Pro 模式和 Ultrafast 呢？**
已经移除。

**怎样停在 272K 以下？**
让 `AGENTS.md` 保持字节一致并放在最前，在大约 200K 时把内容压缩进 `PROGRESS.md`，按路径和行范围读文件。长跑之前用 `scripts/cost_calc.py` 核对价格。

**命令出现警告或请求批准时怎么办？**
停掉那条路径。把信号记入 `BLOCKED.md`。继续下一个互不依赖的切片。不要硬闯。验证者失败三次之后，那个切片也同样记为阻塞。

**API 密钥放哪里？**
在环境里导出 `OPENAI_API_KEY`。`run_astra.py` 不接受密钥参数，也不从文件里读密钥。`.env` 文件已被 gitignore。`AGENTS.md` 要求团队不要碰 `.env*` 和密钥。

**基准数字是我们测的吗？**
不是。Terminal-Bench 4.1、困难开放数学题和 KernelGen 1P 都是厂商报告，来自 OpenAI 2026 年 12 月 11 日的发布材料。

**可以用 OpenRouter 吗？**
那里的 id 是 `openai/gpt-6.3-astra`。这个启动器调用 OpenAI API，模型为 `gpt-6.3-astra`。

**`examples/` 里是什么？**
给一个小型 Express API 加速率限制的示例输出：填好的 `TASK.md`、`EVIDENCE.md` 和 `PR_DESCRIPTION.md`。其中的哈希和退出码只是示意。不是这个仓库里的一次真实运行。

## 阅读全文

[阅读全文](https://x.com/h100envy/status/2132153545310736402)：I Turned GPT-6.3 Astra Into a 24-Hour Autonomous Dev Team (Full Setup)，作者 [@h100envy](https://x.com/h100envy)。

更多免费编程智能体：https://aileak.zip/coding

免费 MCP 服务器：https://aileak.zip/mcp

在 X 上关注 @h100envy：https://x.com/h100envy

联系与赞助只通过：https://t.me/zostaff
